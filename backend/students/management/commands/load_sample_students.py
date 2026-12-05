import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from integrations.registrar import map_student_record
from students.models import Student
from students.services import save_student


class Command(BaseCommand):
    help = "Load the synthetic practice masterlist. This does not call the Registrar API."

    def handle(self, *args, **options):
        path = Path(__file__).resolve().parents[2] / "sample_masterlist.json"
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise CommandError(f"The sample masterlist is not valid JSON: {exc}") from exc
        if not isinstance(rows, list):
            raise CommandError("The sample masterlist must be a list.")

        created = updated = skipped = 0
        for raw in rows:
            mapped, error = map_student_record(raw)
            if error:
                raise CommandError(error)
            outcome = save_student(mapped, Student.Source.SAMPLE)
            if outcome == "created":
                created += 1
            elif outcome == "updated":
                updated += 1
            else:
                skipped += 1

        sample = Student.objects.filter(student_id="2026-0001").first()
        account = User.objects.filter(username="student").first()
        if sample is not None and account is not None and account.role == User.Role.STUDENT:
            account.student_record = sample
            account.save(update_fields=["student_record"])
            self.stdout.write("Linked the student demo account to 2026-0001.")

        self.stdout.write(
            self.style.SUCCESS(
                f"Sample masterlist ready. Created {created}, updated {updated}, skipped {skipped}."
            )
        )
