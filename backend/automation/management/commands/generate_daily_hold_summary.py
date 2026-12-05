from pathlib import Path

from django.core.management.base import BaseCommand

from automation.hold_summary import generate_daily_hold_summaries


class Command(BaseCommand):
    help = "Generate daily HOLD summary reports per office in backend/reports/."

    def add_arguments(self, parser):
        parser.add_argument("--reports-dir", help="Optional custom reports output directory.")

    def handle(self, *args, **options):
        reports_dir = Path(options["reports_dir"]) if options.get("reports_dir") else None
        summary = generate_daily_hold_summaries(reports_dir=reports_dir)
        self.stdout.write(
            self.style.SUCCESS(
                f"Daily HOLD summary generated for {summary['report_date']}: "
                f"total_holds={summary['total_holds']}, files={len(summary['files_written'])}."
            )
        )
