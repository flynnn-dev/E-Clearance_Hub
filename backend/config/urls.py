from django.contrib import admin
from django.urls import include, path

from config.views import CsrfCookieView, HealthView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", HealthView.as_view(), name="health"),
    path("api/v1/auth/csrf/", CsrfCookieView.as_view(), name="auth-csrf"),
    path("api/v1/", include("apps.accounts.urls")),
]
