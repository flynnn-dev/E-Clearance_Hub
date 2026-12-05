from pathlib import Path

from django.core.management.base import BaseCommand

from automation.drop_processor import process_drop_folder


class Command(BaseCommand):
    help = "Verify HMAC manifests and process incoming XML/CSV files from backend/drop_folder/."

    def add_arguments(self, parser):
        parser.add_argument("--drop-dir", help="Optional custom drop folder path.")

    def handle(self, *args, **options):
        drop_dir = Path(options["drop_dir"]) if options.get("drop_dir") else None
        summary = process_drop_folder(drop_dir=drop_dir)
        self.stdout.write(
            self.style.SUCCESS(
                f"Drop-folder run finished: checked={summary['files_checked']}, "
                f"processed={summary['processed_files']}, rejected={summary['rejected_files']}."
            )
        )
