import logging

from django.db import connection
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

logger = logging.getLogger(__name__)


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health(request):
    """Report whether the API process can reach MariaDB.

    This endpoint is public on purpose. It returns no student data and no
    credentials. Later business endpoints stay authenticated by default.
    """
    try:
        connection.ensure_connection()
    except Exception:
        logger.exception("Database health check failed")
        return Response(
            {
                "status": "degraded",
                "service": "DNSC e-Clearance Hub",
                "database": "disconnected",
                "database_name": None,
            },
            status=503,
        )

    return Response(
        {
            "status": "ok",
            "service": "DNSC e-Clearance Hub",
            "database": "connected",
            "database_name": connection.settings_dict["NAME"],
        }
    )
