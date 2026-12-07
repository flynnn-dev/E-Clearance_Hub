from datetime import date
import re

from django.db import transaction
from rest_framework.exceptions import ValidationError

from audit.models import AuditLog
from audit.services import record_event
from clearance.models import (
    ClearanceEvent,
    ClearancePeriod,
    OfficeClearance,
    OverallClearance,
    StudentAffairsRecord,
)
from integrations.holidays import MAX_YEAR, MIN_YEAR, calculate_working_day_deadline
from offices.models import Office
from students.models import Student

REASON_PATTERN = re.compile(r"^[A-Za-z0-9 .,'-]{3,200}$")
PERIOD_NAME_PATTERN = re.compile(r"^[A-Za-z0-9 .,'()/-]{3,120}$")
AFFAIRS_TEXT_PATTERN = re.compile(r"^[A-Za-z0-9 .,'-]{3,200}$")
REQUIRED_OFFICES = set(Office.Code.values)


def ensure_clearance(student: Student) -> OverallClearance:
    """Create a pending row for each office that exists, then calculate the overall status.

    Missing offices stay incomplete, so the student cannot become cleared until
    Registrar, Library, Accounting, and Student Affairs all have a row.
    """
    for office in Office.objects.all():
        OfficeClearance.objects.get_or_create(
            student=student,
            office=office,
            defaults={"status": OfficeClearance.Status.PENDING, "hold_reason": ""},
        )
    return recalculate_overall(student)


def recalculate_overall(student: Student) -> OverallClearance:
    rows = OfficeClearance.objects.filter(student=student).select_related("office")
    by_code = {row.office.office_code: row.status for row in rows}
    if OfficeClearance.Status.HOLD in by_code.values():
        status = OfficeClearance.Status.HOLD
    elif REQUIRED_OFFICES <= set(by_code) and all(
        by_code[code] == OfficeClearance.Status.CLEARED for code in REQUIRED_OFFICES
    ):
        status = OfficeClearance.Status.CLEARED
    else:
        status = OfficeClearance.Status.PENDING

    overall, _created = OverallClearance.objects.get_or_create(
        student=student,
        defaults={"status": status},
    )
    if overall.status != status:
        overall.status = status
        overall.save(update_fields=["status", "updated_at"])
    return overall


def apply_office_decision(record: OfficeClearance, status: str, hold_reason: str, actor) -> OfficeClearance:
    if status not in OfficeClearance.Status.values:
        raise ValidationError({"status": "Status must be CLEARED, HOLD, or PENDING."})

    reason = hold_reason.strip()
    if status == OfficeClearance.Status.HOLD:
        if not REASON_PATTERN.fullmatch(reason):
            raise ValidationError(
                {"hold_reason": "Write a comment telling the student what to do. Use letters, numbers, and simple punctuation."}
            )
    elif reason:
        raise ValidationError({"hold_reason": "A reason is stored only for a hold."})
    else:
        reason = ""

    if record.status == status and record.hold_reason == reason:
        return record

    with transaction.atomic():
        previous = record.status
        record.status = status
        record.hold_reason = reason
        record.updated_by = actor
        record.save()
        ClearanceEvent.objects.create(
            student=record.student,
            office=record.office,
            previous_status=previous,
            new_status=status,
            hold_reason=reason,
            actor=actor,
        )
        reason_text = f" Reason: {reason}." if reason else ""
        record_event(
            action=AuditLog.Action.CLEARANCE,
            actor=actor,
            target=record.student.student_id,
            detail=f"{record.office.office_name}: {previous} to {status}.{reason_text}",
        )
        recalculate_overall(record.student)
    return record


def actor_name(user) -> str:
    if user is None:
        return ""
    full_name = user.get_full_name().strip()
    return full_name or user.username


def office_payload(record: OfficeClearance) -> dict:
    return {
        "id": record.id,
        "office_code": record.office.office_code,
        "office_name": record.office.office_name,
        "status": record.status,
        "hold_reason": record.hold_reason,
        "updated_at": record.updated_at,
    }


def student_payload(student: Student, office_id: int | None = None) -> dict:
    rows = list(student.office_clearances.all())
    if office_id is not None:
        rows = [row for row in rows if row.office_id == office_id]
    overall = getattr(student, "overall", None)
    return {
        "student": {
            "id": student.id,
            "student_id": student.student_id,
            "full_name": student.full_name,
            "program": student.program,
            "year_level": student.year_level,
            "source": student.source,
        },
        "overall_status": overall.status if overall is not None else OfficeClearance.Status.PENDING,
        "offices": [office_payload(row) for row in rows],
    }


def history_payload(student: Student, office_id: int | None = None) -> list[dict]:
    events = student.clearance_events.select_related("office", "actor")
    if office_id is not None:
        events = events.filter(office_id=office_id)
    return [
        {
            "id": event.id,
            "office_code": event.office.office_code,
            "office_name": event.office.office_name,
            "previous_status": event.previous_status,
            "new_status": event.new_status,
            "hold_reason": event.hold_reason,
            "actor_name": actor_name(event.actor),
            "created_at": event.created_at,
        }
        for event in events
    ]


def get_active_clearance_period() -> ClearancePeriod | None:
    return ClearancePeriod.objects.filter(is_active=True).order_by("-updated_at", "-id").first()


def deadline_payload(period: ClearancePeriod | None, holidays_skipped: list[dict] | None = None) -> dict | None:
    if period is None:
        return None
    payload = {
        "id": period.id,
        "name": period.name,
        "start_date": period.start_date.isoformat(),
        "working_days": period.working_days,
        "deadline_date": period.calculated_deadline.isoformat(),
        "holidays_available": period.holidays_available,
        "warning": period.warning,
        "updated_at": period.updated_at,
    }
    if holidays_skipped is not None:
        payload["holidays_skipped"] = holidays_skipped
    return payload


def save_clearance_period(name: str, raw_start_date: str, working_days: int, actor) -> dict:
    clean_name = name.strip()
    if not PERIOD_NAME_PATTERN.fullmatch(clean_name):
        raise ValidationError(
            {"name": "Period name must be 3 to 120 characters using letters, numbers, spaces, or -()/.,'"}
        )

    try:
        parsed_start = date.fromisoformat(raw_start_date.strip())
    except ValueError as exc:
        raise ValidationError({"start_date": "Start date must use YYYY-MM-DD format."}) from exc

    if parsed_start.year < MIN_YEAR or parsed_start.year > MAX_YEAR:
        raise ValidationError({"start_date": f"Start year must be between {MIN_YEAR} and {MAX_YEAR}."})

    if isinstance(working_days, bool) or not isinstance(working_days, int) or working_days < 1 or working_days > 60:
        raise ValidationError({"working_days": "Working days must be a whole number from 1 to 60."})

    result = calculate_working_day_deadline(parsed_start, working_days)
    calculated = date.fromisoformat(result["deadline"])

    with transaction.atomic():
        ClearancePeriod.objects.filter(is_active=True).update(is_active=False)
        period = ClearancePeriod.objects.create(
            name=clean_name,
            start_date=parsed_start,
            working_days=working_days,
            calculated_deadline=calculated,
            holidays_available=result["holidays_available"],
            warning=result["warning"][:255],
            is_active=True,
            updated_by=actor,
        )

    return deadline_payload(period, holidays_skipped=result["holidays_skipped"])


def student_affairs_payload(entry: StudentAffairsRecord) -> dict:
    return {
        "id": entry.id,
        "student_id": entry.student.student_id,
        "full_name": entry.student.full_name,
        "requirement_type": entry.requirement_type,
        "description": entry.description,
        "status": entry.status,
        "created_by": actor_name(entry.created_by),
        "created_at": entry.created_at,
    }


def create_student_affairs_record(
    student_id: str,
    requirement_type: str,
    description: str,
    status: str,
    actor,
) -> StudentAffairsRecord:
    clean_student_id = student_id.strip()
    clean_type = requirement_type.strip()
    clean_desc = description.strip()

    if not re.fullmatch(r"^[A-Za-z0-9-]{4,32}$", clean_student_id):
        raise ValidationError({"student_id": "Enter a valid student ID."})
    if not AFFAIRS_TEXT_PATTERN.fullmatch(clean_type):
        raise ValidationError(
            {"requirement_type": "Requirement type must use letters, numbers, and simple punctuation."}
        )
    if not AFFAIRS_TEXT_PATTERN.fullmatch(clean_desc):
        raise ValidationError(
            {"description": "Description must use letters, numbers, and simple punctuation."}
        )
    if status not in OfficeClearance.Status.values:
        raise ValidationError({"status": "Status must be CLEARED, HOLD, or PENDING."})

    student = Student.objects.filter(student_id=clean_student_id).first()
    if student is None:
        raise ValidationError({"student_id": "Student ID was not found in the masterlist."})

    ensure_clearance(student)
    office_row = OfficeClearance.objects.select_related("student", "office").get(
        student=student,
        office__office_code=Office.Code.STUDENT_AFFAIRS,
    )
    hold_reason = f"{clean_type} - {clean_desc}"[:200] if status == OfficeClearance.Status.HOLD else ""

    with transaction.atomic():
        entry = StudentAffairsRecord.objects.create(
            student=student,
            requirement_type=clean_type,
            description=clean_desc,
            status=status,
            created_by=actor,
        )
        apply_office_decision(office_row, status, hold_reason, actor)

    return entry
