import re

from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsAdmin
from accounts.validation import reject_unexpected_fields
from audit.models import AuditLog
from audit.services import record_event
from clearance.analytics import build_analytics
from clearance.slip import SlipError, build_slip, verify_slip
from clearance.models import OfficeClearance, StudentAffairsRecord
from clearance.services import (
    apply_office_decision,
    create_student_affairs_record,
    deadline_payload,
    get_active_clearance_period,
    history_payload,
    save_clearance_period,
    student_affairs_payload,
    student_payload,
)
from offices.models import Office
from students.models import Student

LIST_PARAMS = {"search", "status", "page", "page_size"}
ANALYTICS_PARAMS = {
    "program",
    "year_level",
    "office",
    "status",
    "date_from",
    "date_to",
    "period",
    "year",
    "grain",
    "search",
    "sort",
    "page",
    "page_size",
}
AFFAIRS_PARAMS = {"search", "page", "page_size"}
DECISION_FIELDS = {"status", "hold_reason"}
SETTINGS_FIELDS = {"name", "start_date", "working_days"}
AFFAIRS_FIELDS = {"student_id", "requirement_type", "description", "status"}
SLIP_FIELDS = {"qr_text"}
TEXT_PATTERN = re.compile(r"^[A-Za-z0-9 ._-]{1,150}$")


def _clean_text(value: str, label: str):
    value = value.strip()
    if value and not TEXT_PATTERN.fullmatch(value):
        return None, Response({"detail": f"{label} contains characters that are not allowed."}, status=400)
    return value, None


def _page_number(value: str, label: str, default: int, maximum: int):
    if value is None or value == "":
        return default, None
    if not value.isdigit():
        return None, Response({"detail": f"{label} must be a whole number."}, status=400)
    number = int(value)
    if number < 1 or number > maximum:
        return None, Response({"detail": f"{label} is out of range."}, status=400)
    return number, None


def _students():
    return Student.objects.select_related("overall").prefetch_related(
        Prefetch(
            "office_clearances",
            queryset=OfficeClearance.objects.select_related("office").order_by("office__office_name"),
        )
    )


def _can_decide(user, record: OfficeClearance) -> bool:
    if user.role == User.Role.ADMIN:
        return True
    return user.role == User.Role.STAFF and user.assigned_office_id == record.office_id


class ClearanceListView(APIView):
    """Office decisions for administrators and the signed-in staff office."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role == User.Role.STUDENT:
            return Response({"detail": "You can only view your own clearance."}, status=403)
        if request.user.role not in {User.Role.ADMIN, User.Role.STAFF}:
            return Response({"detail": "You cannot view clearance records."}, status=403)
        if request.user.role == User.Role.STAFF and request.user.assigned_office_id is None:
            return Response({"detail": "This staff account is not assigned to an office."}, status=403)

        rejected = reject_unexpected_fields(request.query_params, LIST_PARAMS)
        if rejected is not None:
            return rejected

        search, error = _clean_text(request.query_params.get("search", ""), "Search")
        if error:
            return error
        status = request.query_params.get("status", "").strip()
        if status and status not in OfficeClearance.Status.values:
            return Response({"detail": "Status must be CLEARED, HOLD, or PENDING."}, status=400)
        page, error = _page_number(request.query_params.get("page"), "Page", 1, 1000)
        if error:
            return error
        page_size, error = _page_number(request.query_params.get("page_size"), "Page size", 5, 50)
        if error:
            return error

        office_id = request.user.assigned_office_id if request.user.role == User.Role.STAFF else None
        if office_id is None:
            summary_rows = Student.objects.filter(overall__isnull=False)
            summary = {
                "cleared": summary_rows.filter(overall__status=OfficeClearance.Status.CLEARED).count(),
                "hold": summary_rows.filter(overall__status=OfficeClearance.Status.HOLD).count(),
                "pending": summary_rows.filter(overall__status=OfficeClearance.Status.PENDING).count(),
            }
        else:
            office_rows = OfficeClearance.objects.filter(office_id=office_id)
            summary = {
                "cleared": office_rows.filter(status=OfficeClearance.Status.CLEARED).count(),
                "hold": office_rows.filter(status=OfficeClearance.Status.HOLD).count(),
                "pending": office_rows.filter(status=OfficeClearance.Status.PENDING).count(),
            }

        students = _students()
        if search:
            students = students.filter(Q(full_name__icontains=search) | Q(student_id__icontains=search))
        if status and office_id is not None:
            students = students.filter(office_clearances__office_id=office_id, office_clearances__status=status)
        elif status:
            students = students.filter(overall__status=status)

        count = students.count()
        start = (page - 1) * page_size
        page_rows = students.order_by("full_name", "student_id")[start : start + page_size]
        return Response(
            {
                "count": count,
                "page": page,
                "page_size": page_size,
                "summary": summary,
                "results": [student_payload(student, office_id) for student in page_rows],
            }
        )


class ClearanceAnalyticsView(APIView):
    """Aggregated clearance charts for an administrator or one staff office."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role == User.Role.STUDENT:
            return Response({"detail": "You can only view your own clearance."}, status=403)
        if request.user.role not in {User.Role.ADMIN, User.Role.STAFF}:
            return Response({"detail": "You cannot view clearance analytics."}, status=403)
        if request.user.role == User.Role.STAFF and request.user.assigned_office_id is None:
            return Response({"detail": "This staff account is not assigned to an office."}, status=403)
        rejected = reject_unexpected_fields(request.query_params, ANALYTICS_PARAMS)
        if rejected is not None:
            return rejected
        for label, key in (("Program", "program"), ("Year level", "year_level"), ("Search", "search")):
            _, error = _clean_text(request.query_params.get(key, ""), label)
            if error:
                return error
        page, error = _page_number(request.query_params.get("page"), "Page", 1, 1000)
        if error:
            return error
        page_size, error = _page_number(request.query_params.get("page_size"), "Page size", 6, 20)
        if error:
            return error
        try:
            payload = build_analytics(request.user, request.query_params)
        except ValueError as error:
            return Response({"detail": str(error)}, status=400)
        return Response(payload)


class MyClearanceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != User.Role.STUDENT:
            return Response({"detail": "This clearance view is for a student account."}, status=403)
        student = request.user.student_record
        if student is None:
            return Response({"detail": "This account is not linked to a student record."}, status=404)
        student = _students().get(pk=student.pk)
        payload = student_payload(student)
        payload["history"] = history_payload(student)
        payload["deadline"] = deadline_payload(get_active_clearance_period())
        return Response(payload)


class StudentClearanceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, student_pk):
        if request.user.role == User.Role.STUDENT:
            return Response({"detail": "You can only view your own clearance."}, status=403)
        if request.user.role == User.Role.STAFF and request.user.assigned_office_id is None:
            return Response({"detail": "This staff account is not assigned to an office."}, status=403)
        student = get_object_or_404(_students(), pk=student_pk)
        office_id = request.user.assigned_office_id if request.user.role == User.Role.STAFF else None
        payload = student_payload(student, office_id)
        payload["history"] = history_payload(student, office_id)
        return Response(payload)


class OfficeClearanceDecisionView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        if request.user.role == User.Role.STUDENT:
            return Response({"detail": "Students cannot change clearance."}, status=403)
        rejected = reject_unexpected_fields(request.data, DECISION_FIELDS)
        if rejected is not None:
            return rejected

        record = get_object_or_404(
            OfficeClearance.objects.select_related("student", "office"),
            pk=pk,
        )
        if not _can_decide(request.user, record):
            return Response({"detail": "You can change clearance only for your assigned office."}, status=403)

        status = request.data.get("status", "")
        hold_reason = request.data.get("hold_reason", "")
        if not isinstance(status, str) or not isinstance(hold_reason, str):
            return Response({"detail": "Status and hold reason must be text."}, status=400)

        apply_office_decision(record, status, hold_reason, request.user)
        student = _students().get(pk=record.student_id)
        office_id = request.user.assigned_office_id if request.user.role == User.Role.STAFF else None
        return Response(student_payload(student, office_id))


class ClearanceSettingsView(APIView):
    """Read or update the active clearance window and working-day deadline."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        period = get_active_clearance_period()
        return Response({"period": deadline_payload(period)})

    def put(self, request):
        if not IsAdmin().has_permission(request, self):
            return Response({"detail": "Only administrators can update clearance settings."}, status=403)
        rejected = reject_unexpected_fields(request.data, SETTINGS_FIELDS)
        if rejected is not None:
            return rejected

        name = request.data.get("name", "")
        start_date = request.data.get("start_date", "")
        working_days = request.data.get("working_days")

        if not isinstance(name, str) or not isinstance(start_date, str):
            return Response({"detail": "Period name and start date must be text."}, status=400)
        if isinstance(working_days, str) and working_days.strip().isdigit():
            working_days = int(working_days.strip())

        payload = save_clearance_period(name, start_date, working_days, request.user)
        return Response({"period": payload})


def _can_manage_student_affairs(user: User) -> bool:
    if user.role == User.Role.ADMIN:
        return True
    return (
        user.role == User.Role.STAFF
        and user.assigned_office_id is not None
        and user.assigned_office.office_code == Office.Code.STUDENT_AFFAIRS
    )


class StudentAffairsRecordView(APIView):
    """Manual Student Affairs requirement entries."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not _can_manage_student_affairs(request.user):
            return Response(
                {"detail": "Only Student Affairs staff and administrators can view these entries."},
                status=403,
            )

        rejected = reject_unexpected_fields(request.query_params, AFFAIRS_PARAMS)
        if rejected is not None:
            return rejected

        search, error = _clean_text(request.query_params.get("search", ""), "Search")
        if error:
            return error
        page, error = _page_number(request.query_params.get("page"), "Page", 1, 1000)
        if error:
            return error
        page_size, error = _page_number(request.query_params.get("page_size"), "Page size", 10, 50)
        if error:
            return error

        rows = StudentAffairsRecord.objects.select_related("student", "created_by")
        if search:
            rows = rows.filter(
                Q(student__student_id__icontains=search)
                | Q(student__full_name__icontains=search)
                | Q(requirement_type__icontains=search)
            )

        count = rows.count()
        start = (page - 1) * page_size
        return Response(
            {
                "count": count,
                "page": page,
                "page_size": page_size,
                "results": [student_affairs_payload(item) for item in rows[start : start + page_size]],
            }
        )

    def post(self, request):
        if not _can_manage_student_affairs(request.user):
            return Response(
                {"detail": "Only Student Affairs staff and administrators can record Student Affairs entries."},
                status=403,
            )

        rejected = reject_unexpected_fields(request.data, AFFAIRS_FIELDS)
        if rejected is not None:
            return rejected

        student_id = request.data.get("student_id", "")
        requirement_type = request.data.get("requirement_type", "")
        description = request.data.get("description", "")
        status = request.data.get("status", "")
        if not all(isinstance(v, str) for v in (student_id, requirement_type, description, status)):
            return Response({"detail": "All Student Affairs fields must be text."}, status=400)

        entry = create_student_affairs_record(
            student_id,
            requirement_type,
            description,
            status,
            request.user,
        )
        return Response(student_affairs_payload(entry), status=201)


class ClearanceSlipView(APIView):
    """Signed QR payload for the signed-in student, only when fully cleared."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != User.Role.STUDENT:
            return Response({"detail": "This clearance slip is for a student account."}, status=403)
        student = request.user.student_record
        if student is None:
            return Response({"detail": "This account is not linked to a student record."}, status=404)
        student = _students().get(pk=student.pk)
        payload = build_slip(student)
        if payload is None:
            return Response(
                {"detail": "A clearance slip is available only when every office has approved."},
                status=403,
            )
        return Response(payload)


class ClearanceSlipVerifyView(APIView):
    """Staff and administrators check a code presented from a student's slip."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.role not in {User.Role.ADMIN, User.Role.STAFF}:
            return Response({"detail": "Only staff and administrators can check a clearance slip."}, status=403)
        if request.user.role == User.Role.STAFF and request.user.assigned_office_id is None:
            return Response({"detail": "This staff account is not assigned to an office."}, status=403)

        rejected = reject_unexpected_fields(request.data, SLIP_FIELDS)
        if rejected is not None:
            return rejected
        qr_text = request.data.get("qr_text", "")
        if not isinstance(qr_text, str):
            return Response({"detail": "This slip could not be verified."}, status=400)

        try:
            result = verify_slip(qr_text)
        except SlipError as exc:
            return Response({"detail": exc.message}, status=400)

        record_event(
            action=AuditLog.Action.SLIP,
            actor=request.user,
            target=result["student_id"],
            detail="Signed clearance slip verified.",
        )
        return Response(result)
