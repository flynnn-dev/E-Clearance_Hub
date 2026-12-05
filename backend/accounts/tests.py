from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.management.commands.seed_demo_accounts import DEMO_ACCOUNTS

User = get_user_model()


def demo_password(username: str) -> str:
    return next(account["password"] for account in DEMO_ACCOUNTS if account["username"] == username)


class HealthApiTests(TestCase):
    def test_health_reports_a_live_database(self):
        response = APIClient().get("/api/health/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "ok")
        self.assertEqual(response.data["database"], "connected")
        self.assertEqual(response.data["database_name"], connection.settings_dict["NAME"])
        self.assertEqual(response.data["service"], "DNSC e-Clearance Hub")

    def test_health_stays_public_when_a_bad_token_is_sent(self):
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION="Token not-a-real-token")

        response = client.get("/api/health/")

        self.assertEqual(response.status_code, 200)


class UserModelTests(TestCase):
    def test_new_user_defaults_to_student_and_stores_a_password_hash(self):
        user = User.objects.create_user(
            username="phase1-check",
            password="phase1-model-check",
        )

        self.assertEqual(user.role, "STUDENT")
        self.assertNotEqual(user.password, "phase1-model-check")
        self.assertTrue(user.password.startswith("pbkdf2_sha256$"))
        self.assertTrue(user.check_password("phase1-model-check"))


class AuthenticationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_accounts")

    def login(self, username: str, password: str | None = None):
        response = APIClient().post(
            "/api/auth/login/",
            {
                "username": username,
                "password": demo_password(username) if password is None else password,
            },
            format="json",
        )
        client = APIClient()
        if response.status_code == 200:
            client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")
        return response, client

    def test_valid_login_returns_a_token_and_role(self):
        response, _client = self.login("admin")

        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.data)
        self.assertEqual(response.data["user"]["role"], "ADMIN")
        self.assertEqual(response.data["user"]["full_name"], "System Administrator")
        self.assertNotIn("password", response.data["user"])
        stored = User.objects.get(username="admin")
        self.assertNotEqual(stored.password, demo_password("admin"))
        self.assertTrue(stored.password.startswith("pbkdf2_sha256$"))

    def test_invalid_password_is_rejected(self):
        response, _client = self.login("admin", password="wrong-password-2026")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["detail"], "Invalid username or password.")

    def test_inactive_account_is_rejected(self):
        user = User.objects.get(username="student")
        user.is_active = False
        user.save(update_fields=["is_active"])

        response, _client = self.login("student")

        self.assertEqual(response.status_code, 401)
        self.assertNotIn("token", response.data)

    def test_logout_removes_the_token(self):
        login_response, client = self.login("library_staff")
        self.assertEqual(login_response.status_code, 200)

        logout_response = client.post("/api/auth/logout/")
        me_response = client.get("/api/auth/me/")

        self.assertEqual(logout_response.status_code, 204)
        self.assertEqual(me_response.status_code, 401)

    def test_current_user_requires_a_token(self):
        response = APIClient().get("/api/auth/me/")

        self.assertEqual(response.status_code, 401)

    def test_login_rejects_unexpected_fields(self):
        response = APIClient().post(
            "/api/auth/login/",
            {
                "username": "admin",
                "password": demo_password("admin"),
                "role": "ADMIN",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("role", response.data["fields"])

    def test_login_rejects_a_username_that_is_not_on_the_allow_list(self):
        response = APIClient().post(
            "/api/auth/login/",
            {"username": "' OR 1=1 --", "password": "x"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["detail"], "Enter a valid username.")


class RoleAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_accounts")

    def client_for(self, username: str) -> APIClient:
        response = APIClient().post(
            "/api/auth/login/",
            {"username": username, "password": demo_password(username)},
            format="json",
        )
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")
        return client

    def test_admin_can_create_a_staff_account_with_a_hashed_password(self):
        response = self.client_for("admin").post(
            "/api/users/",
            {
                "username": "affairs_staff",
                "email": "affairs@dnsc-clearance.local",
                "password": "Equipment-Desk-2026",
                "first_name": "Affairs",
                "last_name": "Staff",
                "role": "STAFF",
                "office_code": "STUDENT_AFFAIRS",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["role"], "STAFF")
        self.assertEqual(response.data["office"]["office_code"], "STUDENT_AFFAIRS")
        self.assertNotIn("password", response.data)
        created = User.objects.get(username="affairs_staff")
        self.assertTrue(created.check_password("Equipment-Desk-2026"))
        self.assertTrue(created.password.startswith("pbkdf2_sha256$"))

    def test_staff_cannot_create_accounts(self):
        response = self.client_for("library_staff").post(
            "/api/users/",
            {
                "username": "extra_staff",
                "email": "extra@dnsc-clearance.local",
                "password": "Equipment-Desk-2026",
                "first_name": "Extra",
                "last_name": "Staff",
                "role": "STAFF",
                "office_code": "LIBRARY",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(User.objects.filter(username="extra_staff").exists())

    def test_student_cannot_list_accounts_or_offices(self):
        client = self.client_for("student")

        self.assertEqual(client.get("/api/users/").status_code, 403)
        self.assertEqual(client.get("/api/offices/").status_code, 403)

    def test_staff_sees_only_the_assigned_office(self):
        library = self.client_for("library_staff").get("/api/offices/")
        accounting = self.client_for("accounting_staff").get("/api/offices/")

        self.assertEqual(library.status_code, 200)
        self.assertEqual([office["office_code"] for office in library.data], ["LIBRARY"])
        self.assertEqual(
            [office["office_code"] for office in accounting.data],
            ["ACCOUNTING"],
        )

    def test_admin_sees_every_office(self):
        response = self.client_for("admin").get("/api/offices/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {office["office_code"] for office in response.data},
            {"REGISTRAR", "LIBRARY", "ACCOUNTING", "STUDENT_AFFAIRS"},
        )

    def test_staff_account_requires_an_office(self):
        response = self.client_for("admin").post(
            "/api/users/",
            {
                "username": "unassigned_staff",
                "email": "unassigned@dnsc-clearance.local",
                "password": "Equipment-Desk-2026",
                "first_name": "Unassigned",
                "last_name": "Staff",
                "role": "STAFF",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("office_code", response.data)
