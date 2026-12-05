"""Registrar API adapter for the IT312 starter-kit mock.

The mock serves GET /api/v1/students?page=&size= with header X-API-Key.
Student objects use separate name fields, program_name, and status.
Page size must stay between 1 and 20. Every 10th request returns HTTP 503
with Retry-After, so a busy response is retried before the sync fails.
"""

import json
import logging
import os
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from urllib.request import Request, urlopen

from audit.services import record_import
from students.services import save_student

logger = logging.getLogger(__name__)

STUDENT_ID_PATTERN_TEXT = r"^[A-Za-z0-9-]{4,32}$"
PAGE_SIZE = 20
MAX_PAGES = 20

ALIASES = {
    "student_id": ("student_id", "studentId", "student_number"),
    "full_name": ("full_name", "fullName", "name"),
    "program": ("program", "program_name", "programName", "course", "program_code", "programCode"),
    "year_level": ("year_level", "yearLevel", "year"),
    "email": ("email",),
    "enrollment_status": ("enrollment_status", "enrollmentStatus", "status"),
}
REQUIRED = ("student_id", "full_name", "program", "year_level", "enrollment_status")


class RegistrarError(Exception):
    def __init__(self, message: str, status_code: int = 502, retry_after: float = 0):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after


def _retry_after_seconds(exc: HTTPError) -> float:
    headers = getattr(exc, "headers", None)
    raw = ""
    if headers is not None:
        raw = headers.get("Retry-After") or ""
    try:
        return min(max(float(raw), 0), 5)
    except (TypeError, ValueError):
        return 0


def _fetch_once(url: str, api_key: str):
    request = Request(
        url,
        headers={"Accept": "application/json", "X-API-Key": api_key},
    )
    try:
        with urlopen(request, timeout=10) as response:
            raw = response.read().decode("utf-8")
    except HTTPError as exc:
        logger.warning("Registrar API returned HTTP %s", exc.code)
        if exc.code == 401:
            raise RegistrarError("The Registrar API rejected the API key.", 401) from exc
        if exc.code == 404:
            raise RegistrarError("The Registrar API address was not found.", 404) from exc
        if exc.code == 400:
            raise RegistrarError("The Registrar API rejected the request.", 400) from exc
        if exc.code == 503:
            raise RegistrarError(
                "The Registrar API is unavailable.",
                503,
                _retry_after_seconds(exc),
            ) from exc
        raise RegistrarError(f"The Registrar API returned HTTP {exc.code}.", 502) from exc
    except (URLError, TimeoutError) as exc:
        logger.exception("Registrar API connection failed")
        raise RegistrarError("The Registrar API could not be reached.", 503) from exc

    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        logger.exception("Registrar API returned malformed JSON")
        raise RegistrarError("The Registrar API returned malformed JSON.", 502) from exc


def fetch_registrar_payload(url: str, api_key: str):
    """Read one Registrar page, retrying the mock API's deliberate HTTP 503."""
    for attempt in range(4):
        try:
            return _fetch_once(url, api_key)
        except RegistrarError as exc:
            if exc.status_code != 503 or attempt == 3:
                raise
            time.sleep(exc.retry_after)


def _first_value(raw: dict, names: tuple[str, ...]) -> str:
    for name in names:
        value = raw.get(name)
        if value not in (None, ""):
            return str(value).strip()
    return ""


def _starter_full_name(raw: dict) -> str:
    first = _first_value(raw, ("first_name", "firstName"))
    middle = _first_value(raw, ("middle_initial", "middleInitial"))
    last = _first_value(raw, ("last_name", "lastName"))
    if middle and len(middle) == 1:
        middle = f"{middle}."
    given = " ".join(part for part in (first, middle) if part)
    return " ".join(part for part in (given, last) if part)


def map_student_record(raw):
    if not isinstance(raw, dict):
        return None, "A student entry was not an object."

    mapped = {}
    for target, aliases in ALIASES.items():
        value = _first_value(raw, aliases)
        if value:
            mapped[target] = value
    if not mapped.get("full_name"):
        full_name = _starter_full_name(raw)
        if full_name:
            mapped["full_name"] = full_name

    missing = [field for field in REQUIRED if not mapped.get(field)]
    if missing:
        return None, f"Missing {', '.join(missing)}."
    if len(mapped["full_name"]) > 200 or len(mapped["program"]) > 150:
        return None, "A field is too long."
    email = mapped.get("email", "")
    if email and "@" not in email:
        return None, "Email is not valid."
    if not re.fullmatch(STUDENT_ID_PATTERN_TEXT, mapped["student_id"]):
        return None, "Student ID has an invalid format."
    mapped["email"] = email
    return mapped, None


def _page_url(url: str, page: int) -> str:
    parts = urlparse(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query["page"] = str(page)
    query.setdefault("size", str(PAGE_SIZE))
    return urlunparse(parts._replace(query=urlencode(query)))


def _split_payload(payload):
    if isinstance(payload, list):
        return payload, None, None, None, False
    if not isinstance(payload, dict):
        raise RegistrarError("The Registrar API returned an unexpected JSON shape.", 502)
    records = payload.get("data")
    if not isinstance(records, list):
        records = payload.get("results", payload.get("students"))
    if not isinstance(records, list):
        raise RegistrarError("The Registrar response did not include a student list.", 502)
    next_url = payload.get("next")
    if next_url is not None and not isinstance(next_url, str):
        next_url = None
    page = payload.get("page")
    total_pages = payload.get("total_pages")
    has_next = payload.get("has_next") is True
    return records, next_url, page, total_pages, has_next


def sync_from_registrar(actor=None) -> dict:
    from imports.models import ImportLog, RejectedRecord

    base_url = os.getenv("REGISTRAR_API_URL", "").strip()
    api_key = os.getenv("REGISTRAR_API_KEY", "").strip()
    if not base_url or not api_key:
        raise RegistrarError(
            "Set REGISTRAR_API_URL and REGISTRAR_API_KEY from the official starter kit before syncing.",
            503,
        )

    created = 0
    updated = 0
    rejected = []
    seen_ids = set()
    url = _page_url(base_url, 1)

    try:
        for _page_number in range(MAX_PAGES):
            payload = fetch_registrar_payload(url, api_key)
            records, next_url, page, total_pages, has_next = _split_payload(payload)
            if not records and not has_next:
                break

            for raw in records:
                mapped, error = map_student_record(raw)
                if error:
                    rejected.append({"reason": error, "record": raw if isinstance(raw, dict) else str(raw)})
                    continue
                if mapped["student_id"] in seen_ids:
                    rejected.append(
                        {"reason": "Duplicate student ID in the Registrar response.", "record": mapped}
                    )
                    continue
                seen_ids.add(mapped["student_id"])
                outcome = save_student(mapped, "REGISTRAR")
                if outcome == "created":
                    created += 1
                elif outcome == "updated":
                    updated += 1

            if next_url:
                url = next_url
                continue
            if has_next:
                current = page if isinstance(page, int) else _page_number + 1
                url = _page_url(base_url, current + 1)
                continue
            if isinstance(page, int) and isinstance(total_pages, int) and page < total_pages:
                url = _page_url(base_url, page + 1)
                continue
            break
    except RegistrarError as exc:
        failed = ImportLog.objects.create(
            file_name="registrar-api-sync.json",
            source_type=ImportLog.SourceType.REGISTRAR_API,
            status=ImportLog.Status.FAILED,
            processed_records=created + updated,
            rejected_records=len(rejected),
            error_message=exc.message,
            uploaded_by=actor,
        )
        record_import(failed)
        raise

    processed = created + updated
    log_status = ImportLog.Status.SUCCESS
    if rejected and processed > 0:
        log_status = ImportLog.Status.PARTIAL
    elif rejected and processed == 0:
        log_status = ImportLog.Status.REJECTED

    log = ImportLog.objects.create(
        file_name="registrar-api-sync.json",
        source_type=ImportLog.SourceType.REGISTRAR_API,
        status=log_status,
        processed_records=processed,
        rejected_records=len(rejected),
        uploaded_by=actor,
    )
    record_import(log)
    for item in rejected[:50]:
        RejectedRecord.objects.create(
            import_log=log,
            source_file="registrar-api-sync.json",
            source_type=ImportLog.SourceType.REGISTRAR_API,
            record_data=json.dumps(item["record"], ensure_ascii=True, default=str)[:4000],
            rejection_reason=str(item["reason"])[:255],
        )

    return {
        "created": created,
        "updated": updated,
        "rejected": rejected[:50],
    }
