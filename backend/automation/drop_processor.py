"""Automated drop-folder processor for signed Library XML and Accounting CSV files."""

import json
import logging
from pathlib import Path
import re
import shutil

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from audit.services import record_import
from automation.manifest import MANIFEST_SUFFIX, manifest_path_for, verify_manifest
from imports.models import ImportLog, ProcessedManifest, RejectedRecord
from imports.services import import_accounting_csv, import_library_xml

FILENAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,200}$")
MAX_DROP_BYTES = 5 * 1024 * 1024


def get_automation_logger(logs_dir: Path) -> logging.Logger:
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "automation.log"
    logger = logging.getLogger("dnsc.automation")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    resolved_target = str(log_file.resolve())
    for existing in list(logger.handlers):
        if isinstance(existing, logging.FileHandler) and existing.baseFilename == resolved_target:
            return logger
        logger.removeHandler(existing)
        existing.close()

    handler = logging.FileHandler(resolved_target, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(handler)
    return logger


def _unique_destination(target_dir: Path, file_name: str, stamp: str) -> Path:
    target_dir.mkdir(parents=True, exist_ok=True)
    candidate = target_dir / f"{stamp}_{file_name}"
    counter = 1
    while candidate.exists():
        candidate = target_dir / f"{stamp}_{counter}_{file_name}"
        counter += 1
    return candidate


def _move_with_manifest(
    file_path: Path,
    manifest_path: Path | None,
    target_dir: Path,
    stamp: str,
) -> None:
    if file_path.exists():
        shutil.move(str(file_path), str(_unique_destination(target_dir, file_path.name, stamp)))
    if manifest_path is not None and manifest_path.exists():
        shutil.move(str(manifest_path), str(_unique_destination(target_dir, manifest_path.name, stamp)))


def _record_verification_failure(
    file_name: str,
    source_type: str,
    reason: str,
    raw_manifest: dict | None,
) -> ImportLog:
    payload = json.dumps(raw_manifest, ensure_ascii=True, default=str) if raw_manifest is not None else file_name
    log = ImportLog.objects.create(
        file_name=file_name[:255],
        source_type=source_type,
        status=ImportLog.Status.REJECTED,
        processed_records=0,
        rejected_records=1,
        error_message=reason,
        uploaded_by=None,
    )
    RejectedRecord.objects.create(
        import_log=log,
        source_file=file_name[:255],
        source_type=source_type,
        record_data=payload[:4000],
        rejection_reason=reason[:255],
    )
    record_import(log)
    return log


def _detect_source_type(file_name: str) -> str | None:
    lower = file_name.lower()
    if lower.endswith(".xml"):
        return ImportLog.SourceType.LIBRARY_XML
    if lower.endswith(".csv"):
        return ImportLog.SourceType.ACCOUNTING_CSV
    return None


def process_drop_folder(
    drop_dir: Path | None = None,
    archive_dir: Path | None = None,
    rejected_dir: Path | None = None,
    logs_dir: Path | None = None,
    secret: str | None = None,
) -> dict:
    """Process all incoming files in ``drop_folder/``, verify HMAC manifests, import, and archive."""
    base_dir = Path(settings.BASE_DIR)
    drop_path = Path(drop_dir) if drop_dir is not None else base_dir / "drop_folder"
    archive_path = Path(archive_dir) if archive_dir is not None else base_dir / "archive"
    rejected_path = Path(rejected_dir) if rejected_dir is not None else base_dir / "rejected"
    logs_path = Path(logs_dir) if logs_dir is not None else base_dir / "logs"

    for directory in (drop_path, archive_path, rejected_path, logs_path):
        directory.mkdir(parents=True, exist_ok=True)

    logger = get_automation_logger(logs_path)
    stamp = timezone.localtime().strftime("%Y%m%d_%H%M%S")

    entries = sorted(
        (item for item in drop_path.iterdir() if item.is_file() and item.name != ".gitkeep"),
        key=lambda item: item.name.lower(),
    )
    data_files = [item for item in entries if not item.name.lower().endswith(MANIFEST_SUFFIX)]

    results = []
    processed_files = 0
    rejected_files = 0

    for file_path in data_files:
        manifest_path = manifest_path_for(file_path)
        manifest_present = manifest_path if manifest_path.exists() else None

        if not FILENAME_PATTERN.fullmatch(file_path.name):
            reason = "Filename contains characters that are not allowed."
            log = _record_verification_failure(file_path.name, ImportLog.SourceType.LIBRARY_XML, reason, None)
            _move_with_manifest(file_path, manifest_present, rejected_path, stamp)
            logger.warning("REJECTED %s: %s", file_path.name, reason)
            rejected_files += 1
            results.append({"file_name": file_path.name, "status": log.status, "reason": reason})
            continue

        source_type = _detect_source_type(file_path.name)
        if source_type is None:
            reason = "Unsupported file extension in drop folder (expected .xml or .csv)."
            log = _record_verification_failure(file_path.name, ImportLog.SourceType.LIBRARY_XML, reason, None)
            _move_with_manifest(file_path, manifest_present, rejected_path, stamp)
            logger.warning("REJECTED %s: %s", file_path.name, reason)
            rejected_files += 1
            results.append({"file_name": file_path.name, "status": log.status, "reason": reason})
            continue

        if file_path.stat().st_size > MAX_DROP_BYTES:
            reason = "Dropped file exceeds the 5 MB size limit."
            log = _record_verification_failure(file_path.name, source_type, reason, None)
            _move_with_manifest(file_path, manifest_present, rejected_path, stamp)
            logger.warning("REJECTED %s: %s", file_path.name, reason)
            rejected_files += 1
            results.append({"file_name": file_path.name, "status": log.status, "reason": reason})
            continue

        ok, manifest_info, failure_reason = verify_manifest(
            file_path,
            manifest_path,
            source_type,
            secret=secret,
        )
        if not ok or manifest_info is None:
            log = _record_verification_failure(file_path.name, source_type, failure_reason, manifest_info)
            _move_with_manifest(file_path, manifest_present, rejected_path, stamp)
            logger.warning("REJECTED %s (%s): %s", file_path.name, source_type, failure_reason)
            rejected_files += 1
            results.append({"file_name": file_path.name, "status": log.status, "reason": failure_reason})
            continue

        raw_bytes = file_path.read_bytes()
        with transaction.atomic():
            if source_type == ImportLog.SourceType.LIBRARY_XML:
                import_log = import_library_xml(raw_bytes, file_path.name, actor=None)
            else:
                import_log = import_accounting_csv(raw_bytes, file_path.name, actor=None)

            ProcessedManifest.objects.create(
                file_name=manifest_info["file_name"],
                source_type=manifest_info["source_type"],
                nonce=manifest_info["nonce"],
                file_sha256=manifest_info["file_sha256"],
                signature=manifest_info["signature"],
                issued_at=manifest_info["issued_at"],
                import_log=import_log,
            )

        _move_with_manifest(file_path, manifest_path, archive_path, stamp)
        logger.info(
            "PROCESSED %s (%s): status=%s valid=%s rejected=%s",
            file_path.name,
            source_type,
            import_log.status,
            import_log.processed_records,
            import_log.rejected_records,
        )
        processed_files += 1
        results.append(
            {
                "file_name": file_path.name,
                "source_type": source_type,
                "status": import_log.status,
                "processed_records": import_log.processed_records,
                "rejected_records": import_log.rejected_records,
            }
        )

    # Move any orphan manifest files whose data file was missing.
    orphan_manifests = sorted(
        (item for item in drop_path.iterdir() if item.is_file() and item.name.lower().endswith(MANIFEST_SUFFIX)),
        key=lambda item: item.name.lower(),
    )
    for orphan in orphan_manifests:
        reason = "Orphan manifest file: matching XML/CSV data file was not found in drop_folder."
        log = _record_verification_failure(orphan.name, ImportLog.SourceType.LIBRARY_XML, reason, None)
        _move_with_manifest(orphan, None, rejected_path, stamp)
        logger.warning("REJECTED %s: %s", orphan.name, reason)
        rejected_files += 1
        results.append({"file_name": orphan.name, "status": log.status, "reason": reason})

    if not data_files and not orphan_manifests:
        logger.info("Drop folder check completed: no incoming files found.")

    return {
        "files_checked": len(data_files) + len(orphan_manifests),
        "processed_files": processed_files,
        "rejected_files": rejected_files,
        "results": results,
    }
