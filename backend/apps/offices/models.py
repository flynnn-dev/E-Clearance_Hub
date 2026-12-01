from django.db import models


class Office(models.Model):
    """One participating office. The Hub seeds exactly four rows."""

    class SourceKind(models.TextChoices):
        API = "api", "REST API"
        XML = "xml", "XML export"
        CSV = "csv", "CSV export"
        MANUAL = "manual", "Manual entry"

    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=120)
    source_kind = models.CharField(max_length=16, choices=SourceKind.choices)
    display_order = models.PositiveSmallIntegerField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order"]

    def __str__(self) -> str:
        return self.name
