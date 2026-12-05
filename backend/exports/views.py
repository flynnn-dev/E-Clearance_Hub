from django.http import HttpResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.validation import reject_unexpected_fields
from audit.models import AuditLog
from audit.services import record_event
from clearance.models import OfficeClearance
from exports.services import (
    ReportLimitError,
    clearance_records,
    render_csv,
    render_json,
    render_xml,
    report_filename,
)

REPORT_PARAMS = {"export", "status"}
FORMATS = {"csv", "json", "xml"}
CONTENT_TYPES = {
    "csv": "text/csv; charset=utf-8",
    "json": "application/json; charset=utf-8",
    "xml": "application/xml; charset=utf-8",
}


class ClearanceReportView(APIView):
    """Download the clearance report as CSV, JSON, or XML."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role == User.Role.STUDENT:
            return Response({"detail": "Students cannot download office reports."}, status=403)
        if request.user.role not in {User.Role.ADMIN, User.Role.STAFF}:
            return Response({"detail": "You cannot download this report."}, status=403)
        if request.user.role == User.Role.STAFF and request.user.assigned_office_id is None:
            return Response({"detail": "This staff account is not assigned to an office."}, status=403)

        rejected = reject_unexpected_fields(request.query_params, REPORT_PARAMS)
        if rejected is not None:
            return rejected

        export_format = request.query_params.get("export", "").strip().lower()
        if export_format not in FORMATS:
            return Response({"detail": "Export must be csv, json, or xml."}, status=400)

        status = request.query_params.get("status", "").strip()
        if status and status not in OfficeClearance.Status.values:
            return Response({"detail": "Status must be CLEARED, HOLD, or PENDING."}, status=400)

        try:
            records, scope = clearance_records(request.user, status)
        except ReportLimitError:
            return Response(
                {"detail": "The report is limited to 5000 students. Narrow the status filter."},
                status=400,
            )

        if export_format == "csv":
            body = render_csv(records)
        elif export_format == "json":
            body = render_json(records, scope, status)
        else:
            body = render_xml(records, scope, status)

        filename = report_filename(scope, status, export_format)
        record_event(
            action=AuditLog.Action.REPORT,
            actor=request.user,
            target=filename,
            detail=f"{export_format.upper()} clearance report for {scope}. {len(records)} records.",
        )
        response = HttpResponse(body, content_type=CONTENT_TYPES[export_format])
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response
