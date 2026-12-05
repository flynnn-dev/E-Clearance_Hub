import re

from django.db.models import Q
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.validation import reject_unexpected_fields
from audit.models import AuditLog

LIST_PARAMS = {"action", "search", "page", "page_size"}
SEARCH_PATTERN = re.compile(r"^[A-Za-z0-9 ._-]{1,150}$")


def _page_number(value: str | None, label: str, default: int, maximum: int):
    if value is None or value == "":
        return default, None
    if not str(value).isdigit():
        return None, Response({"detail": f"{label} must be a whole number."}, status=400)
    number = int(value)
    if number < 1 or number > maximum:
        return None, Response({"detail": f"{label} is out of range."}, status=400)
    return number, None


def _serialize(entry: AuditLog) -> dict:
    return {
        "id": entry.id,
        "action": entry.action,
        "actor_username": entry.actor_username,
        "actor_role": entry.actor_role,
        "target": entry.target,
        "detail": entry.detail,
        "created_at": entry.created_at,
    }


class AuditLogListView(APIView):
    """Administrators can read the audit log. Rows are written only by the server."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != User.Role.ADMIN:
            return Response({"detail": "Only an administrator can view the audit log."}, status=403)

        rejected = reject_unexpected_fields(request.query_params, LIST_PARAMS)
        if rejected is not None:
            return rejected

        action = request.query_params.get("action", "").strip()
        if action and action not in AuditLog.Action.values:
            return Response({"detail": "Invalid action filter."}, status=400)

        search = request.query_params.get("search", "").strip()
        if search and not SEARCH_PATTERN.fullmatch(search):
            return Response({"detail": "Search contains characters that are not allowed."}, status=400)

        page, error = _page_number(request.query_params.get("page"), "Page", 1, 1000)
        if error:
            return error
        page_size, error = _page_number(request.query_params.get("page_size"), "Page size", 10, 50)
        if error:
            return error

        rows = AuditLog.objects.all()
        if action:
            rows = rows.filter(action=action)
        if search:
            rows = rows.filter(Q(actor_username__icontains=search) | Q(target__icontains=search))

        count = rows.count()
        start = (page - 1) * page_size
        page_rows = rows[start : start + page_size]
        return Response(
            {
                "count": count,
                "page": page,
                "page_size": page_size,
                "results": [_serialize(entry) for entry in page_rows],
            }
        )
