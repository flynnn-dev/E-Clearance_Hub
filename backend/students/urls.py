from django.urls import path

from students.views import (
    MyStudentRecordView,
    StudentDetailView,
    StudentFilterView,
    StudentListView,
    StudentSyncView,
)

urlpatterns = [
    path("students/", StudentListView.as_view(), name="student-list"),
    path("students/filters/", StudentFilterView.as_view(), name="student-filters"),
    path("students/me/", MyStudentRecordView.as_view(), name="student-me"),
    path("students/sync/", StudentSyncView.as_view(), name="student-sync"),
    path("students/<int:pk>/", StudentDetailView.as_view(), name="student-detail"),
]
