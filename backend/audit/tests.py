from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.management.commands.seed_demo_accounts import DEMO_ACCOUNTS
from audit.models import AuditLog
from clearance.models import OfficeClearance
from imports.services import import_library_xml


def demo_password(username: str) -> str:
    return next(account["password"] for account in DEMO_ACCOUNTS if account["username"] == username)


def client_for(username: str) -> APIClient:
    response = APIClient().post(
        "/api/auth/login/",
        {"username": username, "password": demo_password(username)},
        format="json",
    )
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")
    return client


class AuditLogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_accounts")
        call_command("load_sample_students")

    def test_login_logout_and_a_rejected_password_are_recorded_without_the_secret(self):
        password = demo_password("admin")
        login = APIClient().post(
            "/api/auth/login/",
            {"username": "admin", "password": password},
            format="json",
        )
        self.assertEqual(login.status_code, 200)

        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Token {login.data['token']}")
        logout = client.post("/api/auth/logout/")
        self.assertEqual(logout.status_code, 204)

        rejected = APIClient().post(
            "/api/auth/login/",
            {"username": "admin", "password": "wrong-password-2026"},
            format="json",
        )
        self.assertEqual(rejected.status_code, 401)

        actions = list(AuditLog.objects.values_list("action", flat=True))
        self.assertEqual(actions.count("LOGIN"), 1)
        self.assertEqual(actions.count("LOGOUT"), 1)
        self.assertEqual(actions.count("LOGIN_FAILED"), 1)

        stored = " ".join(AuditLog.objects.values_list("detail", flat=True))
        stored += " ".join(AuditLog.objects.values_list("target", flat=True))
        self.assertNotIn(password, stored)
        self.assertNotIn("wrong-password-2026", stored)
        self.assertTrue(AuditLog.objects.filter(action="LOGIN", actor_username="admin", target="admin").exists())

    def test_only_an_administrator_can_read_the_log(self):
        APIClient().post(
            "/api/auth/login/",
            {"username": "admin", "password": demo_password("admin")},
            format="json",
        )

        admin_response = client_for("admin").get("/api/audit-logs/")
        staff_response = client_for("library_staff").get("/api/audit-logs/")
        student_response = client_for("student").get("/api/audit-logs/")

        self.assertEqual(admin_response.status_code, 200)
        self.assertGreaterEqual(admin_response.data["count"], 1)
        self.assertEqual(staff_response.status_code, 403)
        self.assertEqual(student_response.status_code, 403)

    def test_filters_reject_unexpected_values(self):
        response = client_for("admin").get("/api/audit-logs/", {"action": "LOGIN", "token": "nope"})
        self.assertEqual(response.status_code, 400)

        bad_search = client_for("admin").get("/api/audit-logs/", {"search": "' OR 1=1 --"})
        self.assertEqual(bad_search.status_code, 400)

        filtered = client_for("admin").get("/api/audit-logs/", {"action": "LOGIN", "search": "admin"})
        self.assertEqual(filtered.status_code, 200)
        self.assertTrue(all(row["action"] == "LOGIN" for row in filtered.data["results"]))

    def test_a_clearance_decision_is_recorded_once(self):
        library = OfficeClearance.objects.get(student__student_id="2026-0001", office__office_code="LIBRARY")
        payload = {"status": "HOLD", "hold_reason": "Unreturned books"}
        first = client_for("library_staff").patch(f"/api/clearance/offices/{library.id}/", payload, format="json")
        second = client_for("library_staff").patch(f"/api/clearance/offices/{library.id}/", payload, format="json")

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        rows = AuditLog.objects.filter(action="CLEARANCE", target="2026-0001")
        self.assertEqual(rows.count(), 1)
        self.assertIn("Unreturned books", rows.get().detail)
        self.assertEqual(rows.get().actor_username, "library_staff")

    def test_a_finished_import_is_recorded(self):
        xml_bytes = (
            b"<library_records><record><student_id>2026-0001</student_id>"
            b"<unreturned_books>0</unreturned_books><unpaid_fines>0</unpaid_fines></record></library_records>"
        )
        log = import_library_xml(xml_bytes, "library_batch.xml")

        self.assertEqual(log.status, "SUCCESS")
        entry = AuditLog.objects.get(action="IMPORT", target="library_batch.xml")
        self.assertIn("LIBRARY_XML SUCCESS", entry.detail)
        self.assertIn("1 valid", entry.detail)
