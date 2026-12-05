from django.contrib import admin

from clearance.models import (
    ClearanceEvent,
    ClearancePeriod,
    OfficeClearance,
    OverallClearance,
    StudentAffairsRecord,
)


@admin.register(OfficeClearance)
class OfficeClearanceAdmin(admin.ModelAdmin):
    list_display = ("student", "office", "status", "hold_reason", "updated_by", "updated_at")
    list_filter = ("status", "office")
    search_fields = ("student__student_id", "student__full_name", "hold_reason")
    readonly_fields = ("updated_at",)


@admin.register(OverallClearance)
class OverallClearanceAdmin(admin.ModelAdmin):
    list_display = ("student", "status", "updated_at")
    list_filter = ("status",)
    search_fields = ("student__student_id", "student__full_name")
    readonly_fields = ("updated_at",)


@admin.register(ClearanceEvent)
class ClearanceEventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "student", "office", "previous_status", "new_status", "actor")
    list_filter = ("new_status", "office")
    search_fields = ("student__student_id", "hold_reason")
    readonly_fields = ("created_at",)


@admin.register(ClearancePeriod)
class ClearancePeriodAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "working_days", "calculated_deadline", "is_active", "updated_at")
    list_filter = ("is_active", "holidays_available")
    readonly_fields = ("updated_at",)


@admin.register(StudentAffairsRecord)
class StudentAffairsRecordAdmin(admin.ModelAdmin):
    list_display = ("created_at", "student", "requirement_type", "status", "created_by")
    list_filter = ("status",)
    search_fields = ("student__student_id", "requirement_type", "description")
    readonly_fields = ("created_at",)
