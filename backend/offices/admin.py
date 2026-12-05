from django.contrib import admin

from offices.models import Office


@admin.register(Office)
class OfficeAdmin(admin.ModelAdmin):
    list_display = ("office_name", "office_code")
    search_fields = ("office_name", "office_code")
