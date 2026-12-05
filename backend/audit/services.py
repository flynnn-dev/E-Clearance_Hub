import re

from audit.models import AuditLog

SAFE_TEXT = re.compile(r"[^A-Za-z0-9 .,'()/_:-]")
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{3,150}$")
ROLES = {"ADMIN", "STAFF", "STUDENT"}


def _safe(value: str, limit: int) -> str:
    text = SAFE_TEXT.sub(" ", value or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit] or "unknown"


def record_event(*, action: str, target: str, detail: str, actor=None, actor_username: str = "") -> AuditLog:
    """Append one audit row. Callers pass a description, never a password or token."""
    username = ""
    role = ""
    linked = None
    if actor is not None and getattr(actor, "is_authenticated", False):
        linked = actor
        username = actor.username
        role = getattr(actor, "role", "") or ""
    elif actor_username and USERNAME_PATTERN.fullmatch(actor_username):
        username = actor_username

    if role not in ROLES:
        role = ""

    return AuditLog.objects.create(
        actor=linked,
        actor_username=username[:150],
        actor_role=role,
        action=action,
        target=_safe(target, 200),
        detail=_safe(detail, 300),
    )


def record_import(import_log) -> AuditLog:
    return record_event(
        action=AuditLog.Action.IMPORT,
        actor=import_log.uploaded_by,
        target=import_log.file_name,
        detail=(
            f"{import_log.source_type} {import_log.status}. "
            f"{import_log.processed_records} valid, {import_log.rejected_records} rejected."
        ),
    )
