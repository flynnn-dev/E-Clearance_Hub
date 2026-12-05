"""Daily HOLD summary generator per office for scheduled automation."""

import csv
from datetime import date
import json
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from automation.drop_processor import get_automation_logger
from clearance.models import OfficeClearance
from offices.models import Office


def mask_student_id(student_id: str) -> str:
    """Mask a student ID for exported/posted summary reports (e.g. 2026-0002 -> 2026-***2)."""
    clean = student_id.strip()
    if not clean:
        return ""
    if "-" in clean:
        prefix, suffix = clean.split("-", 1)
        if len(suffix) <= 1:
            return f"{prefix}-*"
        return f"{prefix}-{'*' * (len(suffix) - 1)}{suffix[-1]}"
    if len(clean) <= 3:
        return "*" * (len(clean) - 1) + clean[-1]
    return "*" * (len(clean) - 3) + clean[-3:]


def generate_daily_hold_summaries(
    reports_dir: Path | None = None,
    logs_dir: Path | None = None,
    report_date: date | None = None,
) -> dict:
    """Generate per-office CSV and combined JSON daily HOLD summaries in ``backend/reports/``."""
    base_dir = Path(settings.BASE_DIR)
    reports_path = Path(reports_dir) if reports_dir is not None else base_dir / "reports"
    logs_path = Path(logs_dir) if logs_dir is not None else base_dir / "logs"

    reports_path.mkdir(parents=True, exist_ok=True)
    logger = get_automation_logger(logs_path)

    target_date = report_date or timezone.localdate()
    date_str = target_date.isoformat()
    generated_at = timezone.now().isoformat()

    offices_payload = []
    files_written = []
    total_holds = 0

    for office in Office.objects.order_by("office_name"):
        hold_rows = (
            OfficeClearance.objects.filter(office=office, status=OfficeClearance.Status.HOLD)
            .select_related("student")
            .order_by("student__student_id")
        )

        items = []
        csv_name = f"hold_summary_{office.office_code}_{date_str}.csv"
        csv_path = reports_path / csv_name

        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["masked_student_id", "program", "year_level", "hold_reason", "updated_at"])
            for row in hold_rows:
                masked_id = mask_student_id(row.student.student_id)
                updated_str = row.updated_at.isoformat() if row.updated_at else ""
                writer.writerow(
                    [
                        masked_id,
                        row.student.program,
                        row.student.year_level,
                        row.hold_reason,
                        updated_str,
                    ]
                )
                items.append(
                    {
                        "masked_student_id": masked_id,
                        "program": row.student.program,
                        "year_level": row.student.year_level,
                        "hold_reason": row.hold_reason,
                        "updated_at": updated_str,
                    }
                )

        files_written.append(str(csv_path))
        total_holds += len(items)
        offices_payload.append(
            {
                "office_code": office.office_code,
                "office_name": office.office_name,
                "hold_count": len(items),
                "csv_file": csv_name,
                "holds": items,
            }
        )

    json_name = f"daily_hold_summary_{date_str}.json"
    json_path = reports_path / json_name
    summary_payload = {
        "report_date": date_str,
        "generated_at": generated_at,
        "total_holds": total_holds,
        "offices": offices_payload,
    }
    json_path.write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")
    files_written.append(str(json_path))

    logger.info(
        "DAILY HOLD SUMMARY (%s): offices=%s total_holds=%s files=%s",
        date_str,
        len(offices_payload),
        total_holds,
        len(files_written),
    )

    return {
        "report_date": date_str,
        "generated_at": generated_at,
        "total_holds": total_holds,
        "offices": offices_payload,
        "files_written": files_written,
    }
