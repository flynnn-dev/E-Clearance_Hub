import re

from rest_framework.response import Response

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{3,150}$")


def reject_unexpected_fields(data, allowed: set[str]):
    """Refuse any JSON field that this endpoint did not ask for.

    An allow-list is safer than trying to block a list of bad field names,
    because a new unexpected field is rejected automatically.
    """
    if not isinstance(data, dict):
        return Response({"detail": "Request body must be a JSON object."}, status=400)

    unexpected = sorted(set(data) - allowed)
    if unexpected:
        return Response(
            {"detail": "Unexpected fields.", "fields": unexpected},
            status=400,
        )
    return None
