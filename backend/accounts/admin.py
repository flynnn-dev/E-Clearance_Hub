from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from accounts.models import User


@admin.register(User)
class HubUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Clearance Hub role", {"fields": ("role", "assigned_office", "student_record")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Clearance Hub role", {"fields": ("role", "assigned_office", "student_record")}),
    )
    list_display = ("username", "email", "role", "assigned_office", "is_active")
    list_filter = ("role", "assigned_office", "is_active", "is_staff")
