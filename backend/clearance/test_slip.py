from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.management.commands.seed_demo_accounts import DEMO_ACCOUNTS
from audit.models import AuditLog
from clearance.models import OfficeClearance
from clearance.services import recalculate_overall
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


def clear_student(student_id: str) -> None:
    student = Student.objects.get(student_id=student_id)
    OfficeClearance.objects.filter(student=student).update(status="CLEARED", hold_reason="")
    recalculate_overall(student)


class ClearanceSlipTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_accounts")
        call_command("load_sample_students")

    def test_a_slip_is_refused_until_every_office_has_approved(self):
        response = client_for("student").get("/api/clearance/slip/")

        self.assertEqual(response.status_code, 403)
        self.assertIn("every office", response.data["detail"])
        self.assertNotIn("qr_text", response.data)
        self.assertEqual(client_for("admin").get("/api/clearance/slip/").status_code, 403)

    def test_a_cleared_student_receives_a_signed_code_that_staff_can_check(self):
        clear_student("2026-0001")
        issued = client_for("student").get("/api/clearance/slip/")

        self.assertEqual(issued.status_code, 200)
        self.assertEqual(issued.data["overall_status"], "CLEARED")
        self.assertNotIn("email", issued.data)
        self.assertTrue(issued.data["qr_text"].startswith("DNSC1|2026-0001|"))
        self.assertNotIn(demo_password("student"), issued.data["qr_text"])

        checked = client_for("library_staff").post(
            "/api/clearance/slip/verify/",
            {"qr_text": issued.data["qr_text"]},
            format="json",
        )
        self.assertEqual(checked.status_code, 200)
        self.assertEqual(checked.data["student_id"], "2026-0001")
        self.assertEqual(checked.data["full_name"], "Sample Student One")
        self.assertTrue(AuditLog.objects.filter(action="SLIP", target="2026-0001", actor_username="library_staff").exists())

        denied = client_for("student").post(
            "/api/clearance/slip/verify/",
            {"qr_text": issued.data["qr_text"]},
            format="json",
        )
        self.assertEqual(denied.status_code, 403)

    def test_a_changed_code_or_a_later_hold_does_not_verify(self):
        clear_student("2026-0001")
        qr_text = client_for("student").get("/api/clearance/slip/").data["qr_text"]
        tampered = qr_text[:-1] + ("0" if qr_text[-1] != "0" else "1")

        bad = client_for("admin").post(
            "/api/clearance/slip/verify/",
            {"qr_text": tampered, "student_id": "2026-0001"},
            format="json",
        )
        self.assertEqual(bad.status_code, 400)

        forged = client_for("admin").post(
            "/api/clearance/slip/verify/",
            {"qr_text": tampered},
            format="json",
        )
        self.assertEqual(forged.status_code, 400)
        self.assertEqual(forged.data["detail"], "This slip could not be verified.")

        library = OfficeClearance.objects.get(student__student_id="2026-0001", office__office_code="LIBRARY")
        library.status = "HOLD"
        library.hold_reason = "Unreturned books"
        library.save(update_fields=["status", "hold_reason"])
        recalculate_overall(library.student)

        held = client_for("admin").post(
            "/api/clearance/slip/verify/",
            {"qr_text": qr_text},
            format="json",
        )
        self.assertEqual(held.status_code, 400)
        self.assertIn("no longer valid", held.data["detail"])
