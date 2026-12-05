from datetime import date
import io
import json
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from accounts.management.commands.seed_demo_accounts import DEMO_ACCOUNTS
from integrations.holidays import calculate_working_day_deadline, fetch_public_holidays


class _FakeResponse:
    def __init__(self, payload: bytes):
        self._payload = payload

    def read(self) -> bytes:
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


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


class HolidayIntegrationUnitTests(SimpleTestCase):
    def test_fetch_public_holidays_parses_nager_date_payload(self):
        sample = json.dumps(
            [
                {"date": "2026-01-01", "localName": "Bagong Taon", "name": "New Year's Day"},
                {"date": "2026-12-30", "localName": "Araw ni Rizal", "name": "Rizal Day"},
            ]
        ).encode("utf-8")

        with patch("integrations.holidays.urlopen", return_value=_FakeResponse(sample)):
            holidays, available, warning = fetch_public_holidays(2026)

        self.assertTrue(available)
        self.assertEqual(warning, "")
        self.assertEqual(len(holidays), 2)
        self.assertEqual(holidays[0]["date"], "2026-01-01")
        self.assertEqual(holidays[1]["name"], "Rizal Day")

    def test_fetch_public_holidays_handles_unavailable_api_gracefully(self):
        with patch("integrations.holidays.urlopen", side_effect=URLError("offline")):
            holidays, available, warning = fetch_public_holidays(2026)

        self.assertFalse(available)
        self.assertEqual(holidays, [])
        self.assertIn("Weekends are still excluded", warning)

    def test_fetch_public_holidays_handles_http_error_and_malformed_json(self):
        http_err = HTTPError("https://date.nager.at", 503, "unavailable", hdrs=None, fp=io.BytesIO(b""))
        with patch("integrations.holidays.urlopen", side_effect=http_err):
            holidays, available, _warning = fetch_public_holidays(2026)
        self.assertFalse(available)
        self.assertEqual(holidays, [])

        with patch("integrations.holidays.urlopen", return_value=_FakeResponse(b"{bad-json")):
            holidays, available, warning = fetch_public_holidays(2026)
        self.assertFalse(available)
        self.assertEqual(holidays, [])
        self.assertIn("invalid data", warning)

    def test_working_day_calculator_skips_weekends_and_cross_year_holidays(self):
        # 2026-12-29 (Tue) + 3 working days:
        # 2026-12-30 (Wed) = Rizal Day (skip)
        # 2026-12-31 (Thu) = working day 1
        # 2027-01-01 (Fri) = New Year's Day (skip)
        # 2027-01-02 (Sat) = weekend (skip)
        # 2027-01-03 (Sun) = weekend (skip)
        # 2027-01-04 (Mon) = working day 2
        # 2027-01-05 (Tue) = working day 3
        by_year = {
            2026: ([{"date": "2026-12-30", "local_name": "Rizal Day", "name": "Rizal Day"}], True, ""),
            2027: ([{"date": "2027-01-01", "local_name": "New Year's Day", "name": "New Year's Day"}], True, ""),
        }

        def fake_fetch(year: int):
            return by_year[year]

        with patch("integrations.holidays.fetch_public_holidays", side_effect=fake_fetch):
            result = calculate_working_day_deadline(date(2026, 12, 29), 3)

        self.assertEqual(result["deadline"], "2027-01-05")
        self.assertTrue(result["holidays_available"])
        self.assertEqual(
            [item["date"] for item in result["holidays_skipped"]],
            ["2026-12-30", "2027-01-01"],
        )


class HolidayApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo_accounts")

    def test_holidays_endpoint_requires_authentication(self):
        response = APIClient().get("/api/holidays/")
        self.assertEqual(response.status_code, 401)

    def test_holidays_endpoint_returns_holidays_for_authenticated_user(self):
        sample = [{"date": "2026-06-12", "local_name": "Araw ng Kalayaan", "name": "Independence Day"}]
        with patch("integrations.views.fetch_public_holidays", return_value=(sample, True, "")):
            response = client_for("student").get("/api/holidays/", {"year": "2026"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["year"], 2026)
        self.assertEqual(response.data["country"], "PH")
        self.assertTrue(response.data["available"])
        self.assertEqual(len(response.data["holidays"]), 1)

    def test_holidays_endpoint_validates_year_and_query_params(self):
        client = client_for("admin")

        self.assertEqual(client.get("/api/holidays/", {"year": "bad"}).status_code, 400)
        self.assertEqual(client.get("/api/holidays/", {"year": "1990"}).status_code, 400)
        self.assertEqual(client.get("/api/holidays/", {"country": "US"}).status_code, 400)
