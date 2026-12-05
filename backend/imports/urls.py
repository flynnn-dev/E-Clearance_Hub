from django.urls import path

from imports.views import (
    ImportHistoryView,
    ImportRunView,
    OfficeImportSummaryView,
    RejectedRecordListView,
)

urlpatterns = [
    path("imports/", ImportHistoryView.as_view(), name="import-history"),
    path("imports/rejected/", RejectedRecordListView.as_view(), name="import-rejected"),
    path("imports/run/", ImportRunView.as_view(), name="import-run"),
    path("imports/summary/", OfficeImportSummaryView.as_view(), name="import-summary"),
]
