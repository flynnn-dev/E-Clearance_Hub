import re

from django.db.models import OuterRef, Subquery
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.validation import reject_unexpected_fields
from imports.models import AccountingRecord, ImportLog, LibraryRecord, RejectedRecord
from imports.services import import_accounting_csv, import_library_xml
from offices.models import Office

MAX_IMPORT_BYTES = 5 * 1024 * 1024
FILENAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,200}$")
HISTORY_PARAMS = {"source_type", "status", "page", "page_size"}
REJECTED_PARAMS = {"source_type", "source_file", "page", "page_size"}
RUN_FIELDS = {"source_type", "file"}


def _page_number(value: str | None, label: str, default: int, maximum: int):
    if value is None or value == "":
        return default, None
    if not value.isdigit():
        return None, Response({"detail": f"{label} must be a whole number."}, status=400)
    number = int(value)
    if number < 1 or number > maximum:
        return None, Response({"detail": f"{label} is out of range."}, status=400)
    return number, None


def _allowed_source_types(user: User) -> set[str] | None:
    if user.role == User.Role.ADMIN:
        return set(ImportLog.SourceType.values)
    if user.role == User.Role.STAFF and user.assigned_office_id is not None:
        code = user.assigned_office.office_code
        if code == Office.Code.LIBRARY:
            return {ImportLog.SourceType.LIBRARY_XML}
        if code == Office.Code.ACCOUNTING:
            return {ImportLog.SourceType.ACCOUNTING_CSV}
        return set()
    return None


def _serialize_import_log(entry: ImportLog) -> dict:
    uploaded_by = ""
    if entry.uploaded_by is not None:
        uploaded_by = entry.uploaded_by.get_full_name().strip() or entry.uploaded_by.username
    return {
        "id": entry.id,
        "file_name": entry.file_name,
        "source_type": entry.source_type,
        "status": entry.status,
        "processed_records": entry.processed_records,
        "rejected_records": entry.rejected_records,
        "processed_at": entry.processed_at,
        "error_message": entry.error_message,
        "uploaded_by": uploaded_by,
    }


def _serialize_rejected(item: RejectedRecord) -> dict:
    return {
        "id": item.id,
        "import_log_id": item.import_log_id,
        "source_file": item.source_file,
        "source_type": item.source_type,
        "record_data": item.record_data,
        "rejection_reason": item.rejection_reason,
        "created_at": item.created_at,
    }


def _latest_library_summary() -> dict:
    latest_id = (
        LibraryRecord.objects.filter(student_id=OuterRef("student_id"))
        .order_by("-imported_at", "-id")
        .values("id")[:1]
    )
    rows = LibraryRecord.objects.filter(id=Subquery(latest_id))
    unreturned = sum(row.unreturned_books for row in rows)
    fines = sum(row.unpaid_fines for row in rows)
    students_with_fines = sum(1 for row in rows if row.unpaid_fines > 0)
    return {
        "records": rows.count(),
        "unreturned_books": unreturned,
        "unpaid_fines": f"{fines:.2f}",
        "students_with_fines": students_with_fines,
    }


def _latest_accounting_summary() -> dict:
    latest_id = (
        AccountingRecord.objects.filter(student_id=OuterRef("student_id"))
        .order_by("-imported_at", "-id")
        .values("id")[:1]
    )
    rows = AccountingRecord.objects.filter(id=Subquery(latest_id))
    with_balance = sum(1 for row in rows if row.outstanding_balance > 0)
    total_balance = sum(row.outstanding_balance for row in rows)
    return {
        "records": rows.count(),
        "students_with_balance": with_balance,
        "total_outstanding_balance": f"{total_balance:.2f}",
    }


class ImportHistoryView(APIView):
    """List past XML, CSV, and Registrar API import runs."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        allowed_types = _allowed_source_types(request.user)
        if allowed_types is None:
            return Response({"detail": "Only administrators and staff can view import history."}, status=403)

        rejected = reject_unexpected_fields(request.query_params, HISTORY_PARAMS)
        if rejected is not None:
            return rejected

        source_type = request.query_params.get("source_type", "").strip()
        if source_type and source_type not in ImportLog.SourceType.values:
            return Response({"detail": "Invalid source_type filter."}, status=400)

        status = request.query_params.get("status", "").strip()
        if status and status not in ImportLog.Status.values:
            return Response({"detail": "Invalid status filter."}, status=400)

        page, error = _page_number(request.query_params.get("page"), "Page", 1, 1000)
        if error:
            return error
        page_size, error = _page_number(request.query_params.get("page_size"), "Page size", 10, 50)
        if error:
            return error

        logs = ImportLog.objects.select_related("uploaded_by").filter(source_type__in=allowed_types)
        if source_type:
            logs = logs.filter(source_type=source_type)
        if status:
            logs = logs.filter(status=status)

        count = logs.count()
        start = (page - 1) * page_size
        page_rows = logs[start : start + page_size]
        return Response(
            {
                "count": count,
                "page": page,
                "page_size": page_size,
                "results": [_serialize_import_log(entry) for entry in page_rows],
            }
        )


class RejectedRecordListView(APIView):
    """List rejected import rows with original payload and reason."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        allowed_types = _allowed_source_types(request.user)
        if allowed_types is None:
            return Response({"detail": "Only administrators and staff can view rejected records."}, status=403)

        rejected = reject_unexpected_fields(request.query_params, REJECTED_PARAMS)
        if rejected is not None:
            return rejected

        source_type = request.query_params.get("source_type", "").strip()
        if source_type and source_type not in ImportLog.SourceType.values:
            return Response({"detail": "Invalid source_type filter."}, status=400)

        source_file = request.query_params.get("source_file", "").strip()
        if source_file and not FILENAME_PATTERN.fullmatch(source_file):
            return Response({"detail": "Source filename contains invalid characters."}, status=400)

        page, error = _page_number(request.query_params.get("page"), "Page", 1, 1000)
        if error:
            return error
        page_size, error = _page_number(request.query_params.get("page_size"), "Page size", 10, 50)
        if error:
            return error

        rows = RejectedRecord.objects.filter(source_type__in=allowed_types)
        if source_type:
            rows = rows.filter(source_type=source_type)
        if source_file:
            rows = rows.filter(source_file__icontains=source_file)

        count = rows.count()
        start = (page - 1) * page_size
        page_rows = rows[start : start + page_size]
        return Response(
            {
                "count": count,
                "page": page,
                "page_size": page_size,
                "results": [_serialize_rejected(item) for item in page_rows],
            }
        )


class ImportRunView(APIView):
    """Upload and execute an authorized Library XML or Accounting CSV import."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        allowed_types = _allowed_source_types(request.user)
        if allowed_types is None or not (allowed_types & {ImportLog.SourceType.LIBRARY_XML, ImportLog.SourceType.ACCOUNTING_CSV}):
            return Response({"detail": "You are not authorized to run file imports."}, status=403)

        unexpected = sorted(set(request.data.keys()) - RUN_FIELDS)
        if unexpected:
            return Response({"detail": "Unexpected fields.", "fields": unexpected}, status=400)

        source_type = str(request.data.get("source_type", "")).strip()
        if source_type not in {ImportLog.SourceType.LIBRARY_XML, ImportLog.SourceType.ACCOUNTING_CSV}:
            return Response({"detail": "source_type must be LIBRARY_XML or ACCOUNTING_CSV."}, status=400)

        if source_type not in allowed_types:
            return Response({"detail": "You can only import files for your assigned office."}, status=403)

        uploaded = request.FILES.get("file")
        if uploaded is None:
            return Response({"detail": "Select an XML or CSV file to upload."}, status=400)

        file_name = uploaded.name.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
        if not FILENAME_PATTERN.fullmatch(file_name):
            return Response({"detail": "Filename contains characters that are not allowed."}, status=400)

        expected_ext = ".xml" if source_type == ImportLog.SourceType.LIBRARY_XML else ".csv"
        if not file_name.lower().endswith(expected_ext):
            return Response({"detail": f"Expected a {expected_ext} file for {source_type}."}, status=400)

        if uploaded.size > MAX_IMPORT_BYTES:
            return Response({"detail": "Import file exceeds the 5 MB limit."}, status=400)

        raw_bytes = uploaded.read()
        if source_type == ImportLog.SourceType.LIBRARY_XML:
            log = import_library_xml(raw_bytes, file_name, actor=request.user)
        else:
            log = import_accounting_csv(raw_bytes, file_name, actor=request.user)

        rejections = [_serialize_rejected(item) for item in log.rejections.all()[:20]]
        status_code = 400 if log.status == ImportLog.Status.FAILED and log.processed_records == 0 else 200
        return Response(
            {
                "import_log": _serialize_import_log(log),
                "rejected": rejections,
            },
            status=status_code,
        )


class OfficeImportSummaryView(APIView):
    """Summary counters for Admin, Library, and Accounting dashboards."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        allowed_types = _allowed_source_types(request.user)
        if allowed_types is None:
            return Response({"detail": "Only administrators and staff can view import summaries."}, status=403)

        recent = [
            _serialize_import_log(item)
            for item in ImportLog.objects.select_related("uploaded_by")
            .filter(source_type__in=allowed_types)[:5]
        ]

        payload: dict = {"recent_imports": recent}
        if request.user.role == User.Role.ADMIN or ImportLog.SourceType.LIBRARY_XML in allowed_types:
            payload["library"] = _latest_library_summary()
        if request.user.role == User.Role.ADMIN or ImportLog.SourceType.ACCOUNTING_CSV in allowed_types:
            payload["accounting"] = _latest_accounting_summary()
        return Response(payload)
