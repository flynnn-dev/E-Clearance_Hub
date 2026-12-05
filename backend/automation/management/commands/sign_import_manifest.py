from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from automation.manifest import ManifestConfigurationError, write_manifest
from imports.models import ImportLog


class Command(BaseCommand):
    help = "Generate an HMAC-SHA256 .manifest.json file for a Library XML or Accounting CSV file."

    def add_arguments(self, parser):
        parser.add_argument("file_path", help="Path to the XML or CSV file to sign.")
        parser.add_argument(
            "--source-type",
            choices=[ImportLog.SourceType.LIBRARY_XML, ImportLog.SourceType.ACCOUNTING_CSV],
            help="Source type (auto-detected from .xml/.csv extension if omitted).",
        )

    def handle(self, *args, **options):
        target = Path(options["file_path"])
        if not target.exists() or not target.is_file():
            raise CommandError(f"File not found: {target}")

        source_type = options.get("source_type")
        if not source_type:
            lower = target.name.lower()
            if lower.endswith(".xml"):
                source_type = ImportLog.SourceType.LIBRARY_XML
            elif lower.endswith(".csv"):
                source_type = ImportLog.SourceType.ACCOUNTING_CSV
            else:
                raise CommandError("Cannot infer source type; pass --source-type LIBRARY_XML or ACCOUNTING_CSV.")

        try:
            manifest_path = write_manifest(target, source_type)
        except ManifestConfigurationError as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(self.style.SUCCESS(f"Signed manifest written to {manifest_path}"))
