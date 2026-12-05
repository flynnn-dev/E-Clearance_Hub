from django.contrib import admin
from django.urls import include, path

from config.views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health, name="health"),
    path("api/", include("accounts.urls")),
    path("api/", include("offices.urls")),
    path("api/", include("students.urls")),
    path("api/", include("clearance.urls")),
    path("api/", include("integrations.urls")),
    path("api/", include("imports.urls")),
    path("api/", include("audit.urls")),
    path("api/", include("exports.urls")),
]
