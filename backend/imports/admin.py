from django.contrib import admin

from imports.models import AccountingRecord, ImportLog, LibraryRecord, ProcessedManifest, RejectedRecord


@admin.register(ImportLog)
class ImportLogAdmin(admin.ModelAdmin):
    list_display = ("processed_at", "source_type", "file_name", "status", "processed_records", "rejected_records")
    list_filter = ("source_type", "status")
    search_fields = ("file_name", "error_message")
    readonly_fields = ("processed_at",)


@admin.register(RejectedRecord)
class RejectedRecordAdmin(admin.ModelAdmin):
    list_display = ("created_at", "source_type", "source_file", "rejection_reason")
    list_filter = ("source_type",)
    search_fields = ("source_file", "rejection_reason", "record_data")
    readonly_fields = ("created_at",)


@admin.register(LibraryRecord)
class LibraryRecordAdmin(admin.ModelAdmin):
    list_display = ("imported_at", "student", "unreturned_books", "unpaid_fines", "source_file")
    search_fields = ("student__student_id", "student__full_name", "source_file")
    readonly_fields = ("imported_at",)


@admin.register(AccountingRecord)
class AccountingRecordAdmin(admin.ModelAdmin):
    list_display = ("imported_at", "student", "outstanding_balance", "transaction_date", "source_file")
    search_fields = ("student__student_id", "student__full_name", "source_file")
    readonly_fields = ("imported_at",)


@admin.register(ProcessedManifest)
class ProcessedManifestAdmin(admin.ModelAdmin):
    list_display = ("processed_at", "file_name", "source_type", "nonce", "issued_at")
    list_filter = ("source_type",)
    search_fields = ("file_name", "nonce", "file_sha256")
    readonly_fields = ("processed_at",)
