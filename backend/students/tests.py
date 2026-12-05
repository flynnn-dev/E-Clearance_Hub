import io
import json
from unittest.mock import patch
from urllib.error import HTTPError

from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.management.commands.seed_demo_accounts import DEMO_ACCOUNTS
from accounts.models import User
from integrations.registrar import RegistrarError, sync_from_registrar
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


class StudentMasterlistTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_accounts")
        call_command("load_sample_students")

    def test_sample_load_is_idempotent_and_links_the_demo_student(self):
        call_command("load_sample_students")

        self.assertEqual(Student.objects.count(), 8)
        self.assertEqual(Student.objects.filter(student_id="2026-0001").count(), 1)
        account = User.objects.get(username="student")
        self.assertEqual(account.student_record.student_id, "2026-0001")
        self.assertNotEqual(account.student_record.source, "REGISTRAR")

    def test_staff_can_search_and_filter_the_masterlist(self):
        response = client_for("library_staff").get(
            "/api/students/",
            {"search": "Sample Student", "program": "BS Information Technology", "year_level": "1"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["student_id"], "2026-0006")

    def test_student_cannot_list_other_records_but_can_open_their_own(self):
        client = client_for("student")
        own = User.objects.get(username="student").student_record

        self.assertEqual(client.get("/api/students/").status_code, 403)
        self.assertEqual(client.get(f"/api/students/{own.id}/").status_code, 200)
        other = Student.objects.exclude(pk=own.id).first()
        self.assertEqual(client.get(f"/api/students/{other.id}/").status_code, 403)
        me = client.get("/api/students/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["student_id"], "2026-0001")

    def test_search_rejects_characters_outside_the_allow_list(self):
        response = client_for("admin").get("/api/students/", {"search": "' OR 1=1 --"})

        self.assertEqual(response.status_code, 400)

    def test_unknown_query_parameter_is_rejected(self):
        response = client_for("admin").get("/api/students/", {"role": "ADMIN"})

        self.assertEqual(response.status_code, 400)

    def test_sync_without_starter_kit_values_does_not_invent_a_connection(self):
        with patch.dict("os.environ", {"REGISTRAR_API_URL": "", "REGISTRAR_API_KEY": ""}):
            response = client_for("admin").post("/api/students/sync/", {}, format="json")

        self.assertEqual(response.status_code, 503)
        self.assertIn("starter kit", response.data["detail"])

    def test_staff_cannot_sync_or_change_roles(self):
        staff = client_for("library_staff")

        self.assertEqual(staff.post("/api/students/sync/", {}, format="json").status_code, 403)
        student = User.objects.get(username="student")
        self.assertEqual(
            staff.patch(
                f"/api/users/{student.id}/",
                {"role": "STAFF", "office_code": "LIBRARY"},
                format="json",
            ).status_code,
            403,
        )

    def test_admin_can_move_a_staff_account_to_another_office(self):
        accounting = User.objects.get(username="accounting_staff")
        response = client_for("admin").patch(
            f"/api/users/{accounting.id}/",
            {"role": "STAFF", "office_code": "STUDENT_AFFAIRS"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        accounting.refresh_from_db()
        self.assertEqual(accounting.assigned_office.office_code, "STUDENT_AFFAIRS")

    def test_admin_cannot_change_their_own_role(self):
        admin = User.objects.get(username="admin")
        response = client_for("admin").patch(
            f"/api/users/{admin.id}/",
            {"role": "STUDENT"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        admin.refresh_from_db()
        self.assertEqual(admin.role, "ADMIN")

    def test_office_list_includes_assigned_staff(self):
        response = client_for("admin").get("/api/offices/")
        library = next(office for office in response.data if office["office_code"] == "LIBRARY")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(library["staff"][0]["username"], "library_staff")


class RegistrarSyncTests(TestCase):
    def test_malformed_json_is_rejected(self):
        with patch("integrations.registrar.fetch_registrar_payload", side_effect=RegistrarError("The Registrar API returned malformed JSON.", 502)):
            with override_settings():
                with patch.dict("os.environ", {"REGISTRAR_API_URL": "http://registrar.test/students", "REGISTRAR_API_KEY": "test-key"}):
                    with self.assertRaises(RegistrarError) as caught:
                        sync_from_registrar()
        self.assertEqual(caught.exception.status_code, 502)

    def test_http_errors_keep_their_meaning(self):
        cases = {401: 401, 404: 404, 400: 400, 503: 503}
        for status, expected in cases.items():
            error = HTTPError("http://registrar.test/students", status, "error", hdrs=None, fp=io.BytesIO(b"{}"))
            with patch("integrations.registrar.urlopen", side_effect=error):
                with patch.dict("os.environ", {"REGISTRAR_API_URL": "http://registrar.test/students", "REGISTRAR_API_KEY": "test-key"}):
                    with self.assertRaises(RegistrarError) as caught:
                        sync_from_registrar()
            self.assertEqual(caught.exception.status_code, expected)

    def test_valid_pages_create_students_without_duplicates(self):
        pages = [
            {"results": [{"student_id": "2026-1001", "full_name": "Api Student", "program": "BS Information Technology", "year_level": "1", "email": "api@example.test", "enrollment_status": "ENROLLED"}], "page": 1, "total_pages": 2},
            {"results": [{"studentId": "2026-1002", "fullName": "Api Student Two", "program": "BS Computer Science", "yearLevel": "2", "enrollmentStatus": "ENROLLED"}], "page": 2, "total_pages": 2},
        ]

        def fake_fetch(url, api_key):
            if "page=2" in url:
                return pages[1]
            return pages[0]

        with patch("integrations.registrar.fetch_registrar_payload", side_effect=fake_fetch):
            with patch.dict("os.environ", {"REGISTRAR_API_URL": "http://registrar.test/students", "REGISTRAR_API_KEY": "test-key"}):
                first = sync_from_registrar()
                second = sync_from_registrar()

        self.assertEqual(first["created"], 2)
        self.assertEqual(Student.objects.count(), 2)
        self.assertEqual(second["created"], 0)
        self.assertEqual(second["updated"], 2)
        self.assertTrue(json.dumps(second))

    def test_starter_kit_pages_map_split_names_and_retry_a_busy_response(self):
        pages = [
            {
                "page": 1,
                "size": 20,
                "total": 2,
                "has_next": True,
                "data": [
                    {
                        "student_id": "2026-29417",
                        "last_name": "Navarro",
                        "first_name": "Mark",
                        "middle_initial": "D",
                        "program_code": "EDMATH",
                        "program_name": "Bachelor of Secondary Education major in Mathematics",
                        "year_level": 1,
                        "email": "mark.navarro@dnsc.edu.ph",
                        "status": "ENROLLED",
                    }
                ],
            },
            {
                "page": 2,
                "size": 20,
                "total": 2,
                "has_next": False,
                "data": [
                    {
                        "student_id": "2025-81367",
                        "last_name": "Morales",
                        "first_name": "Ana",
                        "middle_initial": "C",
                        "program_name": "Bachelor of Secondary Education major in Mathematics",
                        "year_level": 2,
                        "email": "ana.morales@dnsc.edu.ph",
                        "status": "LOA",
                    }
                ],
            },
        ]
        calls = {"count": 0}

        class FakeResponse:
            def __init__(self, payload):
                self.payload = json.dumps(payload).encode()

            def read(self):
                return self.payload

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, traceback):
                return False

        def fake_urlopen(request, timeout=10):
            calls["count"] += 1
            if calls["count"] == 1:
                raise HTTPError(request.full_url, 503, "busy", {"Retry-After": "0"}, io.BytesIO(b"{}"))
            payload = pages[1] if "page=2" in request.full_url else pages[0]
            return FakeResponse(payload)

        with patch("integrations.registrar.urlopen", side_effect=fake_urlopen):
            with patch.dict(
                "os.environ",
                {"REGISTRAR_API_URL": "http://127.0.0.1:8001/api/v1/students", "REGISTRAR_API_KEY": "pick-your-own-dev-key"},
            ):
                result = sync_from_registrar()

        loa = Student.objects.get(student_id="2025-81367")
        enrolled = Student.objects.get(student_id="2026-29417")
        self.assertEqual(result["created"], 2)
        self.assertEqual(enrolled.full_name, "Mark D. Navarro")
        self.assertEqual(enrolled.program, "Bachelor of Secondary Education major in Mathematics")
        self.assertEqual(enrolled.enrollment_status, "ENROLLED")
        self.assertEqual(enrolled.source, "REGISTRAR")
        self.assertEqual(loa.full_name, "Ana C. Morales")
        self.assertEqual(loa.enrollment_status, "LOA")
