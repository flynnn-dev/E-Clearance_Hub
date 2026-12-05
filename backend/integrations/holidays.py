"""Nager.Date public holiday integration and working-day deadline calculator.

Uses https://date.nager.at/api/v3/PublicHolidays/{year}/PH to exclude
Philippine public holidays alongside Saturdays and Sundays when calculating
clearance deadlines. Falls back gracefully if the external API is unavailable.
"""

from datetime import date, timedelta
import json
import logging
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)

DEFAULT_HOLIDAY_URL_TEMPLATE = "https://date.nager.at/api/v3/PublicHolidays/{year}/PH"
MIN_YEAR = 2000
MAX_YEAR = 2100


def _holiday_url(year: int) -> str:
    template = os.getenv("NAGER_DATE_API_URL", "").strip() or DEFAULT_HOLIDAY_URL_TEMPLATE
    return template.format(year=year)


def fetch_public_holidays(year: int) -> tuple[list[dict], bool, str]:
    """Fetch Philippine public holidays for ``year`` from Nager.Date.

    Returns ``(holidays, available, warning)``. When the external API is
    unreachable or returns invalid data, ``available`` is ``False`` and
    ``holidays`` is empty so callers can continue without crashing.
    """
    if year < MIN_YEAR or year > MAX_YEAR:
        raise ValueError(f"Year must be between {MIN_YEAR} and {MAX_YEAR}.")

    url = _holiday_url(year)
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "DNSC-e-Clearance-Hub/1.0",
        },
    )
    try:
        with urlopen(request, timeout=8) as response:
            raw = response.read().decode("utf-8")
    except HTTPError as exc:
        logger.warning("Nager.Date API returned HTTP %s for year %s", exc.code, year)
        return (
            [],
            False,
            f"Holiday service returned HTTP {exc.code}. Weekends are still excluded.",
        )
    except (URLError, TimeoutError) as exc:
        logger.warning("Nager.Date API connection failed for year %s: %s", year, exc)
        return (
            [],
            False,
            "Holiday service could not be reached. Weekends are still excluded.",
        )

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("Nager.Date API returned malformed JSON for year %s", year)
        return (
            [],
            False,
            "Holiday service returned invalid data. Weekends are still excluded.",
        )

    if not isinstance(payload, list):
        logger.warning("Nager.Date API returned unexpected JSON type for year %s", year)
        return (
            [],
            False,
            "Holiday service returned an unexpected format. Weekends are still excluded.",
        )

    holidays = []
    seen_dates = set()
    for entry in payload:
        if not isinstance(entry, dict):
            continue
        raw_date = str(entry.get("date", "")).strip()
        if not raw_date:
            continue
        try:
            date.fromisoformat(raw_date)
        except ValueError:
            continue
        if raw_date in seen_dates:
            continue
        seen_dates.add(raw_date)
        holidays.append(
            {
                "date": raw_date,
                "local_name": str(entry.get("localName") or entry.get("name") or "").strip(),
                "name": str(entry.get("name") or entry.get("localName") or "").strip(),
            }
        )

    holidays.sort(key=lambda item: item["date"])
    return holidays, True, ""


def is_working_day(day: date, holiday_dates: set[date]) -> bool:
    """Return True when ``day`` is Monday-Friday and not a holiday."""
    return day.weekday() < 5 and day not in holiday_dates


def calculate_working_day_deadline(
    start_date: date,
    working_days: int,
    holiday_map: dict[date, str] | None = None,
) -> dict:
    """Advance ``working_days`` working days from ``start_date``.

    Skips Saturdays, Sundays, and Philippine public holidays. When
    ``holiday_map`` is None, holidays are fetched from Nager.Date per year
    crossed while stepping forward.
    """
    if working_days < 0 or working_days > 365:
        raise ValueError("Working days must be between 0 and 365.")

    loaded_years: dict[int, dict[date, str]] = {}
    holidays_available = True
    warnings: list[str] = []

    def holidays_for_year(year: int) -> dict[date, str]:
        nonlocal holidays_available
        if holiday_map is not None:
            return holiday_map
        if year not in loaded_years:
            items, ok, warning = fetch_public_holidays(year)
            if not ok:
                holidays_available = False
                if warning and warning not in warnings:
                    warnings.append(warning)
            loaded_years[year] = {
                date.fromisoformat(item["date"]): item["name"] or item["local_name"]
                for item in items
            }
        return loaded_years[year]

    current = start_date
    remaining = working_days
    skipped_holidays: list[dict] = []
    seen_skipped: set[date] = set()

    # Ensure start year holidays are loaded even when working_days == 0.
    holidays_for_year(current.year)

    while remaining > 0:
        current += timedelta(days=1)
        year_holidays = holidays_for_year(current.year)
        if current.weekday() >= 5:
            continue
        if current in year_holidays:
            if current not in seen_skipped:
                seen_skipped.add(current)
                skipped_holidays.append(
                    {"date": current.isoformat(), "name": year_holidays[current]}
                )
            continue
        remaining -= 1

    return {
        "start_date": start_date.isoformat(),
        "working_days": working_days,
        "deadline": current.isoformat(),
        "holidays_skipped": skipped_holidays,
        "holidays_available": holidays_available,
        "warning": " ".join(warnings),
    }
