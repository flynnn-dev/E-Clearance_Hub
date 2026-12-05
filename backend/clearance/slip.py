import hashlib
import hmac
import re

from django.conf import settings

from clearance.models import OfficeClearance
from students.models import Student

STUDENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9-]{4,32}$")
HEX_SIGNATURE = re.compile(r"^[0-9a-f]{64}$")
QR_PATTERN = re.compile(
    r"^DNSC1\|[A-Za-z0-9-]{4,32}\|[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:.+\-]{8,48}\|[0-9a-f]{64}$"
)


class SlipError(Exception):
    def __init__(self, message: str):
        self.message = message


def _signature(student_id: str, full_name: str, issued_at: str) -> str:
    payload = f"DNSC1|{student_id}|{full_name}|CLEARED|{issued_at}"
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def _issued_at(student: Student) -> str:
    overall = getattr(student, "overall", None)
    if overall is None:
        return ""
    return overall.updated_at.isoformat()


def build_slip(student: Student) -> dict | None:
    """Return a signed slip, or None when the student is not fully cleared."""
    overall = getattr(student, "overall", None)
    if overall is None or overall.status != OfficeClearance.Status.CLEARED:
        return None
    if "|" in student.full_name or "\n" in student.full_name or "\r" in student.full_name:
        return None

    issued_at = _issued_at(student)
    signature = _signature(student.student_id, student.full_name, issued_at)
    offices = [
        {
            "office_code": row.office.office_code,
            "office_name": row.office.office_name,
            "status": row.status,
        }
        for row in student.office_clearances.all()
    ]
    return {
        "student_id": student.student_id,
        "full_name": student.full_name,
        "program": student.program,
        "year_level": student.year_level,
        "overall_status": overall.status,
        "issued_at": issued_at,
        "offices": offices,
        "qr_text": f"DNSC1|{student.student_id}|{issued_at}|{signature}",
    }


def verify_slip(qr_text: str) -> dict:
    """Check a presented code against the current clearance record.

    A matching signature for an old clearance is reported as no longer valid.
    A code that was never signed returns the same refusal as a bad signature.
    """
    text = qr_text.strip()
    if not QR_PATTERN.fullmatch(text):
        raise SlipError("This slip could not be verified.")

    _prefix, student_id, issued_at, signature = text.split("|")
    if not STUDENT_ID_PATTERN.fullmatch(student_id) or not HEX_SIGNATURE.fullmatch(signature):
        raise SlipError("This slip could not be verified.")

    student = (
        Student.objects.select_related("overall")
        .filter(student_id=student_id)
        .first()
    )
    if student is None:
        raise SlipError("This slip could not be verified.")

    expected = _signature(student.student_id, student.full_name, issued_at)
    if not hmac.compare_digest(expected, signature):
        raise SlipError("This slip could not be verified.")

    overall = getattr(student, "overall", None)
    if (
        overall is None
        or overall.status != OfficeClearance.Status.CLEARED
        or overall.updated_at.isoformat() != issued_at
    ):
        raise SlipError("This slip is no longer valid because the student is not cleared.")

    return {
        "student_id": student.student_id,
        "full_name": student.full_name,
        "program": student.program,
        "overall_status": overall.status,
        "issued_at": issued_at,
    }
