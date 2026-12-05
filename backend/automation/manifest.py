"""HMAC-SHA256 manifest signing and verification for automated drop-folder imports."""

from datetime import datetime
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import uuid

from django.utils import timezone

from imports.models import ImportLog, ProcessedManifest

MANIFEST_SUFFIX = ".manifest.json"
ALLOWED_MANIFEST_FIELDS = {
    "file_name",
    "source_type",
    "nonce",
    "issued_at",
    "sha256",
    "signature",
}
NONCE_PATTERN = re.compile(r"^[A-Za-z0-9._-]{8,128}$")
HEX64_PATTERN = re.compile(r"^[0-9a-f]{64}$")
PLACEHOLDER_SECRETS = {
    "",
    "your_private_hmac_secret",
    "changeme",
    "secret",
    "demo-secret",
}


class ManifestConfigurationError(Exception):
    """Raised when IMPORT_HMAC_SECRET is missing or still uses a placeholder."""


def get_hmac_secret(override: str | None = None) -> str:
    secret = (override if override is not None else os.getenv("IMPORT_HMAC_SECRET", "")).strip()
    if secret in PLACEHOLDER_SECRETS or len(secret) < 16:
        raise ManifestConfigurationError(
            "IMPORT_HMAC_SECRET must be set to a private secret of at least 16 characters."
        )
    return secret


def compute_file_sha256(raw_bytes: bytes) -> str:
    return hashlib.sha256(raw_bytes).hexdigest()


def canonical_manifest_payload(
    file_name: str,
    source_type: str,
    nonce: str,
    issued_at: str,
    file_sha256: str,
) -> str:
    return f"{file_name}|{source_type}|{nonce}|{issued_at}|{file_sha256}"


def compute_hmac_signature(payload: str, secret: str) -> str:
    return hmac.new(
        secret.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def parse_issued_at(raw_value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(raw_value.strip())
    except ValueError:
        return None
    if timezone.is_naive(parsed):
        return timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def manifest_path_for(file_path: Path) -> Path:
    return file_path.parent / f"{file_path.name}{MANIFEST_SUFFIX}"


def build_manifest(
    file_path: Path,
    source_type: str,
    secret: str | None = None,
    nonce: str | None = None,
    issued_at: str | None = None,
) -> dict:
    """Create a signed manifest dictionary for a Library XML or Accounting CSV file."""
    if source_type not in {ImportLog.SourceType.LIBRARY_XML, ImportLog.SourceType.ACCOUNTING_CSV}:
        raise ValueError("source_type must be LIBRARY_XML or ACCOUNTING_CSV.")

    active_secret = get_hmac_secret(secret)
    raw_bytes = file_path.read_bytes()
    file_sha256 = compute_file_sha256(raw_bytes)
    chosen_nonce = (nonce or uuid.uuid4().hex).strip()
    chosen_issued_at = (issued_at or timezone.now().isoformat()).strip()
    payload = canonical_manifest_payload(
        file_path.name,
        source_type,
        chosen_nonce,
        chosen_issued_at,
        file_sha256,
    )
    signature = compute_hmac_signature(payload, active_secret)
    return {
        "file_name": file_path.name,
        "source_type": source_type,
        "nonce": chosen_nonce,
        "issued_at": chosen_issued_at,
        "sha256": file_sha256,
        "signature": signature,
    }


def write_manifest(
    file_path: Path,
    source_type: str,
    manifest_path: Path | None = None,
    secret: str | None = None,
    nonce: str | None = None,
    issued_at: str | None = None,
) -> Path:
    """Sign ``file_path`` and write its ``<filename>.manifest.json`` file."""
    target_path = manifest_path or manifest_path_for(file_path)
    manifest = build_manifest(
        file_path,
        source_type,
        secret=secret,
        nonce=nonce,
        issued_at=issued_at,
    )
    target_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return target_path


def verify_manifest(
    file_path: Path,
    manifest_path: Path,
    expected_source_type: str,
    secret: str | None = None,
) -> tuple[bool, dict | None, str]:
    """Verify manifest format, file SHA-256, HMAC-SHA256 signature, and replay state."""
    try:
        active_secret = get_hmac_secret(secret)
    except ManifestConfigurationError as exc:
        return False, None, str(exc)

    if not manifest_path.exists():
        return False, None, f"Missing signed manifest ({manifest_path.name})."

    try:
        manifest_text = manifest_path.read_text(encoding="utf-8")
        manifest = json.loads(manifest_text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False, None, "Manifest file is not valid UTF-8 JSON."

    if not isinstance(manifest, dict):
        return False, None, "Manifest content must be a JSON object."

    unexpected = sorted(set(manifest.keys()) - ALLOWED_MANIFEST_FIELDS)
    if unexpected:
        return False, manifest, f"Manifest contains unexpected fields: {', '.join(unexpected)}."

    missing = [field for field in sorted(ALLOWED_MANIFEST_FIELDS) if not isinstance(manifest.get(field), str) or not manifest[field].strip()]
    if missing:
        return False, manifest, f"Manifest is missing required fields: {', '.join(missing)}."

    file_name = manifest["file_name"].strip()
    source_type = manifest["source_type"].strip()
    nonce = manifest["nonce"].strip()
    issued_at_raw = manifest["issued_at"].strip()
    declared_sha256 = manifest["sha256"].strip().lower()
    signature = manifest["signature"].strip().lower()

    if file_name != file_path.name:
        return False, manifest, "Manifest file_name does not match the dropped file."
    if source_type != expected_source_type:
        return False, manifest, f"Manifest source_type ({source_type}) does not match {expected_source_type}."
    if not NONCE_PATTERN.fullmatch(nonce):
        return False, manifest, "Manifest nonce format is invalid."
    if not HEX64_PATTERN.fullmatch(declared_sha256):
        return False, manifest, "Manifest sha256 digest format is invalid."
    if not HEX64_PATTERN.fullmatch(signature):
        return False, manifest, "Manifest signature format is invalid."

    issued_dt = parse_issued_at(issued_at_raw)
    if issued_dt is None:
        return False, manifest, "Manifest issued_at must be a valid ISO-8601 timestamp."

    raw_bytes = file_path.read_bytes()
    actual_sha256 = compute_file_sha256(raw_bytes)
    if not hmac.compare_digest(actual_sha256, declared_sha256):
        return False, manifest, "Tampered file detected: SHA-256 digest does not match manifest."

    payload = canonical_manifest_payload(
        file_name,
        source_type,
        nonce,
        issued_at_raw,
        declared_sha256,
    )
    expected_signature = compute_hmac_signature(payload, active_secret)
    if not hmac.compare_digest(expected_signature, signature):
        return False, manifest, "Invalid HMAC signature: manifest was tampered or signed with the wrong secret."

    if ProcessedManifest.objects.filter(nonce=nonce).exists():
        return False, manifest, "Replayed manifest detected: nonce was already processed."
    if ProcessedManifest.objects.filter(file_sha256=actual_sha256).exists():
        return False, manifest, "Replayed file detected: identical file contents were already imported."

    verified = {
        "file_name": file_name,
        "source_type": source_type,
        "nonce": nonce,
        "issued_at": issued_dt,
        "file_sha256": actual_sha256,
        "signature": signature,
    }
    return True, verified, ""
