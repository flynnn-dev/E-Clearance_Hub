from django.db import models


class Student(models.Model):
    """Official student masterlist row.

    SAMPLE rows are synthetic practice data for local development.
    REGISTRAR rows come from the starter-kit API and are the official record.
    """

    class Source(models.TextChoices):
        SAMPLE = "SAMPLE", "Synthetic practice record"
        REGISTRAR = "REGISTRAR", "Registrar API"

    student_id = models.CharField(max_length=32, unique=True)
    full_name = models.CharField(max_length=200)
    program = models.CharField(max_length=150)
    year_level = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    enrollment_status = models.CharField(max_length=32)
    source = models.CharField(max_length=20, choices=Source.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["full_name", "student_id"]
        indexes = [
            models.Index(fields=["program"]),
            models.Index(fields=["year_level"]),
            models.Index(fields=["enrollment_status"]),
        ]

    def __str__(self) -> str:
        return f"{self.student_id} {self.full_name}"
