from django.urls import path

from integrations.views import PublicHolidayListView

urlpatterns = [
    path("holidays/", PublicHolidayListView.as_view(), name="public-holidays"),
]
