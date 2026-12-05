from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.management.commands.seed_demo_accounts import DEMO_ACCOUNTS
from accounts.models import User
from clearance.models import (
    ClearanceEvent,
    ClearancePeriod,
    OfficeClearance,
    OverallClearance,
    StudentAffairsRecord,
)
from offices.models import Office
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


def office_row(student_id: str, office_code: str) -> OfficeClearance:
    return OfficeClearance.objects.get(student__student_id=student_id, office__office_code=office_code)


class ClearanceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_accounts")
        call_command("load_sample_students")

    def test_sample_students_start_pending_at_every_office(self):
        self.assertEqual(OfficeClearance.objects.count(), 32)
        self.assertEqual(OverallClearance.objects.filter(status="PENDING").count(), 8)
        self.assertFalse(OfficeClearance.objects.exclude(status="PENDING").exists())

    def test_hold_requires_a_reason_and_overrides_the_overall_status(self):
        library = office_row("2026-0001", "LIBRARY")
        missing = client_for("library_staff").patch(
            f"/api/clearance/offices/{library.id}/",
            {"status": "HOLD", "hold_reason": ""},
            format="json",
        )
        self.assertEqual(missing.status_code, 400)

        response = client_for("library_staff").patch(
            f"/api/clearance/offices/{library.id}/",
            {"status": "HOLD", "hold_reason": "Unreturned books"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["overall_status"], "HOLD")
        library.refresh_from_db()
        self.assertEqual(library.hold_reason, "Unreturned books")
        self.assertEqual(library.updated_by.username, "library_staff")
        self.assertEqual(ClearanceEvent.objects.filter(student__student_id="2026-0001").count(), 1)
        self.assertEqual(Student.objects.get(student_id="2026-0001").overall.status, "HOLD")

    def test_a_reason_is_rejected_unless_the_status_is_hold(self):
        library = office_row("2026-0001", "LIBRARY")
        response = client_for("library_staff").patch(
            f"/api/clearance/offices/{library.id}/",
            {"status": "CLEARED", "hold_reason": "Unreturned books"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        library.refresh_from_db()
        self.assertEqual(library.status, "PENDING")

    def test_staff_cannot_decide_for_another_office(self):
        accounting = office_row("2026-0001", "ACCOUNTING")
        response = client_for("library_staff").patch(
            f"/api/clearance/offices/{accounting.id}/",
            {"status": "CLEARED", "hold_reason": ""},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        accounting.refresh_from_db()
        self.assertEqual(accounting.status, "PENDING")

    def test_student_can_read_only_their_own_clearance(self):
        client = client_for("student")
        own = client.get("/api/clearance/me/")
        other = Student.objects.get(student_id="2026-0002")

        self.assertEqual(client.get("/api/clearance/").status_code, 403)
        self.assertEqual(client.patch("/api/clearance/offices/1/", {"status": "CLEARED"}, format="json").status_code, 403)
        self.assertEqual(client.get(f"/api/clearance/students/{other.id}/").status_code, 403)
        self.assertEqual(own.status_code, 200)
        self.assertEqual(own.data["student"]["student_id"], "2026-0001")
        self.assertEqual(len(own.data["offices"]), 4)

    def test_overall_is_cleared_only_when_every_required_office_approves(self):
        admin = client_for("admin")
        for code in Office.Code.values:
            row = office_row("2026-0006", code)
            response = admin.patch(
                f"/api/clearance/offices/{row.id}/",
                {"status": "CLEARED", "hold_reason": ""},
                format="json",
            )
            self.assertEqual(response.status_code, 200)

        self.assertEqual(Student.objects.get(student_id="2026-0006").overall.status, "CLEARED")
        self.assertEqual(ClearanceEvent.objects.filter(student__student_id="2026-0006").count(), 4)

        library = office_row("2026-0006", "LIBRARY")
        held = client_for("library_staff").patch(
            f"/api/clearance/offices/{library.id}/",
            {"status": "HOLD", "hold_reason": "Unpaid fines"},
            format="json",
        )
        self.assertEqual(held.status_code, 200)
        self.assertEqual(Student.objects.get(student_id="2026-0006").overall.status, "HOLD")

    def test_pending_remains_when_there_is_no_hold_and_an_office_is_incomplete(self):
        row = office_row("2026-0003", "ACCOUNTING")
        response = client_for("accounting_staff").patch(
            f"/api/clearance/offices/{row.id}/",
            {"status": "CLEARED", "hold_reason": ""},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["overall_status"], "PENDING")

    def test_staff_summary_counts_only_the_assigned_office(self):
        row = office_row("2026-0004", "LIBRARY")
        client_for("library_staff").patch(
            f"/api/clearance/offices/{row.id}/",
            {"status": "HOLD", "hold_reason": "Unreturned books"},
            format="json",
        )

        library = client_for("library_staff").get("/api/clearance/")
        accounting = client_for("accounting_staff").get("/api/clearance/")
        admin = client_for("admin").get("/api/clearance/", {"status": "HOLD"})

        self.assertEqual(library.data["summary"], {"cleared": 0, "hold": 1, "pending": 7})
        self.assertEqual(accounting.data["summary"]["hold"], 0)
        self.assertEqual(admin.data["count"], 1)
        self.assertEqual(admin.data["results"][0]["student"]["student_id"], "2026-0004")
        self.assertEqual(len(library.data["results"][0]["offices"]), 1)

    def test_unexpected_decision_field_is_rejected(self):
        row = office_row("2026-0001", "LIBRARY")
        response = client_for("admin").patch(
            f"/api/clearance/offices/{row.id}/",
            {"status": "CLEARED", "hold_reason": "", "note": "extra"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_history_keeps_the_previous_status_for_the_acting_office(self):
        row = office_row("2026-0002", "STUDENT_AFFAIRS")
        affairs = User.objects.get(username="library_staff")
        affairs.assigned_office = Office.objects.get(office_code="STUDENT_AFFAIRS")
        affairs.save(update_fields=["assigned_office"])

        client_for("library_staff").patch(
            f"/api/clearance/offices/{row.id}/",
            {"status": "HOLD", "hold_reason": "Unreturned equipment"},
            format="json",
        )
        detail = client_for("library_staff").get(f"/api/clearance/students/{row.student_id}/")

        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.data["history"][0]["previous_status"], "PENDING")
        self.assertEqual(detail.data["history"][0]["new_status"], "HOLD")
        self.assertEqual(detail.data["history"][0]["hold_reason"], "Unreturned equipment")

    def test_admin_can_configure_clearance_deadline_and_students_see_it(self):
        fake_holidays = (
            [{"date": "2026-06-12", "local_name": "Araw ng Kalayaan", "name": "Independence Day"}],
            True,
            "",
        )
        with patch("integrations.holidays.fetch_public_holidays", return_value=fake_holidays):
            response = client_for("admin").put(
                "/api/clearance/settings/",
                {
                    "name": "2nd Semester SY 2025-2026",
                    "start_date": "2026-06-10",
                    "working_days": 3,
                },
                format="json",
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["period"]["deadline_date"], "2026-06-16")
        self.assertEqual(ClearancePeriod.objects.filter(is_active=True).count(), 1)

        student_view = client_for("student").get("/api/clearance/me/")
        self.assertEqual(student_view.status_code, 200)
        self.assertEqual(student_view.data["deadline"]["deadline_date"], "2026-06-16")
        self.assertEqual(student_view.data["deadline"]["name"], "2nd Semester SY 2025-2026")

    def test_non_admin_cannot_update_clearance_settings(self):
        self.assertEqual(
            client_for("library_staff")
            .put(
                "/api/clearance/settings/",
                {"name": "Term", "start_date": "2026-06-10", "working_days": 5},
                format="json",
            )
            .status_code,
            403,
        )
        self.assertEqual(
            client_for("student")
            .put(
                "/api/clearance/settings/",
                {"name": "Term", "start_date": "2026-06-10", "working_days": 5},
                format="json",
            )
            .status_code,
            403,
        )

    def test_student_affairs_manual_entry_updates_office_and_blocks_other_staff(self):
        self.assertEqual(
            client_for("library_staff")
            .post(
                "/api/clearance/student-affairs/",
                {
                    "student_id": "2026-0001",
                    "requirement_type": "Unreturned equipment",
                    "description": "Borrowing camera kit",
                    "status": "HOLD",
                },
                format="json",
            )
            .status_code,
            403,
        )

        response = client_for("admin").post(
            "/api/clearance/student-affairs/",
            {
                "student_id": "2026-0001",
                "requirement_type": "Unreturned equipment",
                "description": "Sports jersey not returned",
                "status": "HOLD",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(StudentAffairsRecord.objects.count(), 1)
        affairs_row = office_row("2026-0001", "STUDENT_AFFAIRS")
        self.assertEqual(affairs_row.status, "HOLD")
        self.assertIn("Unreturned equipment", affairs_row.hold_reason)
        self.assertEqual(Student.objects.get(student_id="2026-0001").overall.status, "HOLD")


class ClearanceAnalyticsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_accounts")
        call_command("load_sample_students")

    def test_admin_analytics_use_live_office_counts(self):
        response = client_for("admin").get("/api/clearance/analytics/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["summary"]["students"], 8)
        self.assertEqual(response.data["summary"]["pending"], 8)
        self.assertEqual(response.data["summary"]["offices"], 4)
        self.assertEqual(len(response.data["offices"]), 4)
        self.assertEqual(response.data["trend"], [])

    def test_staff_analytics_stay_inside_the_assigned_office(self):
        response = client_for("library_staff").get("/api/clearance/analytics/?office=ACCOUNTING")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["offices"]), 1)
        self.assertEqual(response.data["offices"][0]["office_code"], "LIBRARY")

    def test_students_cannot_open_institutional_analytics(self):
        self.assertEqual(client_for("student").get("/api/clearance/analytics/").status_code, 403)
