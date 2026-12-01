import pytest
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_health_reports_database_and_session_auth():
    response = APIClient().get("/api/v1/health/")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "dnsc-e-clearance-hub"
    assert body["authentication"] == "session"
    assert body["database"] == "postgresql"


@pytest.mark.django_db
def test_csrf_endpoint_returns_a_token():
    response = APIClient().get("/api/v1/auth/csrf/")

    assert response.status_code == 200
    assert response.json()["csrfToken"]
    assert "csrftoken" in response.cookies
