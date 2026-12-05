import csv
import io
import json
from xml.etree import ElementTree

from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.management.commands.seed_demo_accounts import DEMO_ACCOUNTS
from accounts.models import User
from audit.models import AuditLog
from clearance.models import OfficeClearance
from students.models import Student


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


class ClearanceReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_accounts")
        call_command("load_sample_students")

    def test_student_cannot_download_and_unexpected_input_is_rejected(self):
        denied = client_for("student").get("/api/reports/clearance/", {"export": "csv"})
        self.assertEqual(denied.status_code, 403)

        bad_format = client_for("admin").get("/api/reports/clearance/", {"export": "pdf"})
        self.assertEqual(bad_format.status_code, 400)

        unexpected = client_for("admin").get("/api/reports/clearance/", {"export": "csv", "email": "1"})
        self.assertEqual(unexpected.status_code, 400)

    def test_admin_json_includes_every_office_and_omits_email(self):
        response = client_for("admin").get("/api/reports/clearance/", {"export": "json"})

        self.assertEqual(response.status_code, 200)
        self.assertIn("application/json", response["Content-Type"])
        self.assertIn("clearance-all-offices-", response["Content-Disposition"])
        payload = json.loads(response.content)
        self.assertEqual(payload["count"], 8)
        self.assertEqual(payload["scope"], "all-offices")
        first = payload["records"][0]
        self.assertIn("registrar_status", first)
        self.assertIn("library_status", first)
        self.assertIn("accounting_status", first)
        self.assertIn("student_affairs_status", first)
        self.assertNotIn("email", first)
        self.assertNotIn("student@dnsc-clearance.local", response.content.decode())
        self.assertTrue(
            AuditLog.objects.filter(action="REPORT", actor_username="admin", target__startswith="clearance-all-offices-").exists()
        )

    def test_staff_csv_is_limited_to_the_assigned_office(self):
        library = OfficeClearance.objects.get(student__student_id="2026-0001", office__office_code="LIBRARY")
        library.status = "HOLD"
        library.hold_reason = "Unreturned books"
        library.save(update_fields=["status", "hold_reason"])

        response = client_for("library_staff").get(
            "/api/reports/clearance/",
            {"export": "csv", "status": "HOLD"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("clearance-library-hold-", response["Content-Disposition"])
        text = response.content.decode("utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(text)))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["student_id"], "2026-0001")
        self.assertEqual(rows[0]["office_code"], "LIBRARY")
        self.assertEqual(rows[0]["hold_reason"], "Unreturned books")
        self.assertNotIn("registrar_status", rows[0])
        self.assertNotIn(demo_password("library_staff"), text)

    def test_xml_escapes_text_and_staff_without_an_office_is_refused(self):
        student = Student.objects.get(student_id="2026-0001")
        student.full_name = "Ana & Co"
        student.save(update_fields=["full_name"])
        response = client_for("accounting_staff").get("/api/reports/clearance/", {"export": "xml"})

        self.assertEqual(response.status_code, 200)
        self.assertIn("Ana &amp; Co", response.content.decode())
        root = ElementTree.fromstring(response.content)
        self.assertEqual(root.attrib["scope"], "accounting")
        self.assertEqual(len(root.findall("student")), 8)
        self.assertEqual(root.find("student/office_code").text, "ACCOUNTING")

        staff = User.objects.get(username="library_staff")
        staff.assigned_office = None
        staff.save(update_fields=["assigned_office"])
        refused = client_for("library_staff").get("/api/reports/clearance/", {"export": "csv"})
        self.assertEqual(refused.status_code, 403)

    def test_a_formula_like_value_is_neutralized_in_csv(self):
        from exports.services import render_csv

        body = render_csv([{"student_id": "2026-0001", "full_name": "=cmd()"}]).decode("utf-8-sig")
        self.assertIn("'=cmd()", body)
