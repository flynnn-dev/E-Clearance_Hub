from django.urls import path

from clearance.views import (
    ClearanceAnalyticsView,
    ClearanceListView,
    ClearanceSettingsView,
    ClearanceSlipVerifyView,
    ClearanceSlipView,
    MyClearanceView,
    OfficeClearanceDecisionView,
    StudentAffairsRecordView,
    StudentClearanceView,
)

urlpatterns = [
    path("clearance/", ClearanceListView.as_view(), name="clearance-list"),
    path("clearance/analytics/", ClearanceAnalyticsView.as_view(), name="clearance-analytics"),
    path("clearance/me/", MyClearanceView.as_view(), name="clearance-me"),
    path("clearance/slip/", ClearanceSlipView.as_view(), name="clearance-slip"),
    path("clearance/slip/verify/", ClearanceSlipVerifyView.as_view(), name="clearance-slip-verify"),
    path("clearance/settings/", ClearanceSettingsView.as_view(), name="clearance-settings"),
    path("clearance/student-affairs/", StudentAffairsRecordView.as_view(), name="clearance-student-affairs"),
    path("clearance/students/<int:student_pk>/", StudentClearanceView.as_view(), name="clearance-student"),
    path("clearance/offices/<int:pk>/", OfficeClearanceDecisionView.as_view(), name="clearance-decision"),
]
