from django.contrib import admin

from students.models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("student_id", "full_name", "program", "year_level", "enrollment_status", "source")
    search_fields = ("student_id", "full_name", "program")
    list_filter = ("program", "year_level", "enrollment_status", "source")
    readonly_fields = ("created_at", "updated_at")
