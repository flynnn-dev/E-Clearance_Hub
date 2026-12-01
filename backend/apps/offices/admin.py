from django.contrib import admin

from apps.offices.models import Office


@admin.register(Office)
class OfficeAdmin(admin.ModelAdmin):
    list_display = ("display_order", "name", "code", "source_kind")
    ordering = ("display_order",)
    readonly_fields = ("created_at", "updated_at")
