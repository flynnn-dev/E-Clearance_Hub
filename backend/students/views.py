import re

from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsAdmin
from accounts.validation import reject_unexpected_fields
from integrations.registrar import RegistrarError, sync_from_registrar
from students.models import Student
from students.serializers import StudentSerializer

LIST_PARAMS = {"search", "program", "year_level", "enrollment_status", "page", "page_size"}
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


class StudentListView(APIView):
    """Masterlist for administrators and staff. Students use their own record."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role == User.Role.STUDENT:
            return Response({"detail": "You can only view your own student record."}, status=403)
        if request.user.role not in {User.Role.ADMIN, User.Role.STAFF}:
            return Response({"detail": "You cannot view the student masterlist."}, status=403)

        rejected = reject_unexpected_fields(request.query_params, LIST_PARAMS)
        if rejected is not None:
            return rejected

        search, error = _clean_text(request.query_params.get("search", ""), "Search")
        if error:
            return error
        program, error = _clean_text(request.query_params.get("program", ""), "Program")
        if error:
            return error
        year_level, error = _clean_text(request.query_params.get("year_level", ""), "Year level")
        if error:
            return error
        enrollment_status, error = _clean_text(
            request.query_params.get("enrollment_status", ""),
            "Enrollment status",
        )
        if error:
            return error
        page, error = _page_number(request.query_params.get("page"), "Page", 1, 1000)
        if error:
            return error
        page_size, error = _page_number(request.query_params.get("page_size"), "Page size", 5, 50)
        if error:
            return error

        students = Student.objects.all()
        if search:
            students = students.filter(
                Q(full_name__icontains=search)
                | Q(student_id__icontains=search)
                | Q(program__icontains=search)
            )
        if program:
            students = students.filter(program=program)
        if year_level:
            students = students.filter(year_level=year_level)
        if enrollment_status:
            students = students.filter(enrollment_status=enrollment_status)

        count = students.count()
        start = (page - 1) * page_size
        page_rows = students[start : start + page_size]
        return Response(
            {
                "count": count,
                "page": page,
                "page_size": page_size,
                "results": StudentSerializer(page_rows, many=True).data,
            }
        )


class StudentFilterView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role not in {User.Role.ADMIN, User.Role.STAFF}:
            return Response({"detail": "You cannot view student filters."}, status=403)
        return Response(
            {
                "programs": list(Student.objects.order_by("program").values_list("program", flat=True).distinct()),
                "year_levels": list(
                    Student.objects.order_by("year_level").values_list("year_level", flat=True).distinct()
                ),
                "enrollment_statuses": list(
                    Student.objects.order_by("enrollment_status")
                    .values_list("enrollment_status", flat=True)
                    .distinct()
                ),
            }
        )


class StudentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        student = get_object_or_404(Student, pk=pk)
        user = request.user
        if user.role == User.Role.STUDENT:
            if user.student_record_id != student.id:
                return Response({"detail": "You can only view your own student record."}, status=403)
        elif user.role not in {User.Role.ADMIN, User.Role.STAFF}:
            return Response({"detail": "You cannot view this student record."}, status=403)
        return Response(StudentSerializer(student).data)


class MyStudentRecordView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        student = request.user.student_record
        if student is None:
            return Response({"detail": "This account is not linked to a student record."}, status=404)
        return Response(StudentSerializer(student).data)


class StudentSyncView(APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        try:
            result = sync_from_registrar(actor=request.user)
        except RegistrarError as exc:
            return Response({"detail": exc.message}, status=exc.status_code)
        return Response(result)
