import csv
import io
import json
from xml.sax.saxutils import escape

from django.utils import timezone

from clearance.models import OfficeClearance
from offices.models import Office
from students.models import Student

MAX_REPORT_ROWS = 5000
OFFICE_ORDER = (
    Office.Code.REGISTRAR,
    Office.Code.LIBRARY,
    Office.Code.ACCOUNTING,
    Office.Code.STUDENT_AFFAIRS,
)
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


class ReportLimitError(Exception):
    """Raised when a clearance export would exceed the row cap."""


def _students():
    return Student.objects.select_related("overall").prefetch_related("office_clearances__office")


def _text(value) -> str:
    return "" if value is None else str(value)


def _csv_cell(value) -> str:
    text = _text(value)
    if text.startswith(FORMULA_PREFIXES):
        return f"'{text}"
    return text


def _office_map(student: Student) -> dict[str, OfficeClearance]:
    return {row.office.office_code: row for row in student.office_clearances.all()}


def _base_row(student: Student) -> dict:
    overall = getattr(student, "overall", None)
    return {
        "student_id": student.student_id,
        "full_name": student.full_name,
        "program": student.program,
        "year_level": student.year_level,
        "enrollment_status": student.enrollment_status,
        "source": student.source,
        "overall_status": overall.status if overall is not None else OfficeClearance.Status.PENDING,
    }


def _admin_row(student: Student) -> dict:
    row = _base_row(student)
    offices = _office_map(student)
    for code in OFFICE_ORDER:
        record = offices.get(code)
        key = code.lower()
        row[f"{key}_status"] = record.status if record is not None else ""
        row[f"{key}_hold_reason"] = record.hold_reason if record is not None else ""
    return row


def _staff_row(student: Student, office_code: str) -> dict:
    row = _base_row(student)
    record = _office_map(student).get(office_code)
    row["office_code"] = office_code
    row["office_status"] = record.status if record is not None else ""
    row["hold_reason"] = record.hold_reason if record is not None else ""
    return row


def clearance_records(user, status: str) -> tuple[list[dict], str]:
    """Rows the signed-in account is allowed to export.

    Administrators receive every office. Staff receive only their assigned office.
    Email addresses are left out of the file.
    """
    office_code = None
    if user.role == user.Role.STAFF:
        office_code = user.assigned_office.office_code

    students = _students()
    if status and office_code is not None:
        students = students.filter(
            office_clearances__office__office_code=office_code,
            office_clearances__status=status,
        )
    elif status:
        students = students.filter(overall__status=status)

    count = students.count()
    if count > MAX_REPORT_ROWS:
        raise ReportLimitError()

    ordered = students.order_by("full_name", "student_id")
    if office_code is None:
        return [_admin_row(student) for student in ordered], "all-offices"
    return [_staff_row(student, office_code) for student in ordered], office_code.lower().replace("_", "-")


def report_filename(scope: str, status: str, extension: str) -> str:
    date_label = timezone.localdate().isoformat()
    status_part = f"-{status.lower()}" if status else ""
    return f"clearance-{scope}{status_part}-{date_label}.{extension}"


def render_csv(records: list[dict]) -> bytes:
    buffer = io.StringIO()
    fieldnames = list(records[0].keys()) if records else [
        "student_id",
        "full_name",
        "program",
        "year_level",
        "enrollment_status",
        "source",
        "overall_status",
    ]
    writer = csv.DictWriter(buffer, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    for record in records:
        writer.writerow({key: _csv_cell(record.get(key, "")) for key in fieldnames})
    return buffer.getvalue().encode("utf-8-sig")


def render_json(records: list[dict], scope: str, status: str) -> bytes:
    payload = {
        "report": "clearance",
        "scope": scope,
        "status": status,
        "generated_at": timezone.localtime().isoformat(),
        "count": len(records),
        "records": records,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def _xml_element(name: str, value: str) -> str:
    return f"<{name}>{escape(_text(value))}</{name}>"


def render_xml(records: list[dict], scope: str, status: str) -> bytes:
    generated_at = escape(timezone.localtime().isoformat())
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        (
            f'<clearance_report scope="{escape(scope)}" status="{escape(status)}"'
            f' generated_at="{generated_at}" count="{len(records)}">'
        ),
    ]
    for record in records:
        lines.append("  <student>")
        for key, value in record.items():
            lines.append(f"    {_xml_element(key, value)}")
        lines.append("  </student>")
    lines.append("</clearance_report>")
    return "\n".join(lines).encode("utf-8")
