from django.conf import settings
from django.db import models


class ImportLog(models.Model):
    """Execution record for each XML, CSV, or API import batch."""

    class SourceType(models.TextChoices):
        LIBRARY_XML = "LIBRARY_XML", "Library XML"
        ACCOUNTING_CSV = "ACCOUNTING_CSV", "Accounting CSV"
        REGISTRAR_API = "REGISTRAR_API", "Registrar API"

    class Status(models.TextChoices):
        SUCCESS = "SUCCESS", "Success"
        PARTIAL = "PARTIAL", "Partial"
        FAILED = "FAILED", "Failed"
        REJECTED = "REJECTED", "Rejected"

    file_name = models.CharField(max_length=255)
    source_type = models.CharField(max_length=32, choices=SourceType.choices)
    status = models.CharField(max_length=20, choices=Status.choices)
    processed_records = models.PositiveIntegerField(default=0)
    rejected_records = models.PositiveIntegerField(default=0)
    processed_at = models.DateTimeField(auto_now_add=True)
    error_message = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="import_logs",
    )

    class Meta:
        ordering = ["-processed_at", "-id"]

    def __str__(self) -> str:
        return f"{self.source_type} {self.file_name} ({self.status})"


class RejectedRecord(models.Model):
    """Row or XML item rejected during validation; never silently discarded."""

    import_log = models.ForeignKey(
        ImportLog,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="rejections",
    )
    source_file = models.CharField(max_length=255)
    source_type = models.CharField(max_length=32, choices=ImportLog.SourceType.choices)
    record_data = models.TextField()
    rejection_reason = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"{self.source_file}: {self.rejection_reason}"


class LibraryRecord(models.Model):
    """Imported Library borrower status for one student."""

    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="library_records",
    )
    unreturned_books = models.PositiveIntegerField(default=0)
    unpaid_fines = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    source_file = models.CharField(max_length=255)
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-imported_at", "-id"]

    def __str__(self) -> str:
        return f"{self.student_id} books={self.unreturned_books} fines={self.unpaid_fines}"


class AccountingRecord(models.Model):
    """Imported Accounting balance snapshot for one student."""

    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="accounting_records",
    )
    outstanding_balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    transaction_date = models.DateField()
    source_file = models.CharField(max_length=255)
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-imported_at", "-id"]

    def __str__(self) -> str:
        return f"{self.student_id} balance={self.outstanding_balance}"


class ProcessedManifest(models.Model):
    """Tracks verified HMAC manifests so replayed or duplicate files are rejected."""

    file_name = models.CharField(max_length=255)
    source_type = models.CharField(max_length=32, choices=ImportLog.SourceType.choices)
    nonce = models.CharField(max_length=128, unique=True)
    file_sha256 = models.CharField(max_length=64, db_index=True)
    signature = models.CharField(max_length=128)
    issued_at = models.DateTimeField()
    processed_at = models.DateTimeField(auto_now_add=True)
    import_log = models.ForeignKey(
        ImportLog,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="manifests",
    )

    class Meta:
        ordering = ["-processed_at", "-id"]

    def __str__(self) -> str:
        return f"{self.file_name} ({self.nonce})"
