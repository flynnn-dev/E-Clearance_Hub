from django.contrib import admin

from audit.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "action", "actor_username", "actor_role", "target")
    list_filter = ("action", "actor_role")
    search_fields = ("actor_username", "target", "detail")
    readonly_fields = (
        "actor",
        "actor_username",
        "actor_role",
        "action",
        "target",
        "detail",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
