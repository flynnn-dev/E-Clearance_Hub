import logging

from django.db import OperationalError, connection
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger(__name__)


class HealthView(APIView):
    """Public readiness check used by the frontend and by setup tests."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except OperationalError:
            logger.exception("Database health check failed")
            return Response(
                {"status": "unavailable", "authentication": "session"},
                status=503,
            )
        return Response(
            {
                "status": "ok",
                "service": "dnsc-e-clearance-hub",
                "authentication": "session",
                "database": "postgresql",
            }
        )


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfCookieView(APIView):
    """Give the React app the CSRF cookie required for later session login."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"csrfToken": get_token(request)})
