from django.db import models


class Office(models.Model):
    """One institutional office that can clear a student."""

    class Code(models.TextChoices):
        REGISTRAR = "REGISTRAR", "Registrar"
        LIBRARY = "LIBRARY", "Library"
        ACCOUNTING = "ACCOUNTING", "Accounting"
        STUDENT_AFFAIRS = "STUDENT_AFFAIRS", "Student Affairs"

    office_name = models.CharField(max_length=100)
    office_code = models.CharField(max_length=32, unique=True, choices=Code.choices)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["office_name"]

    def __str__(self) -> str:
        return self.office_name
