from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.accounts.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "role", "office", "is_active", "is_staff")
    list_filter = ("role", "office", "is_active", "is_staff")
    search_fields = ("username", "email", "first_name", "last_name")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Hub access", {"fields": ("role", "office")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Hub access", {"fields": ("role", "office")}),
    )
