from django.urls import path

from exports.views import ClearanceReportView

urlpatterns = [
    path("reports/clearance/", ClearanceReportView.as_view(), name="clearance-report"),
]
