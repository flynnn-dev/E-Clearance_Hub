from django.urls import path

from offices.views import OfficeListView

urlpatterns = [
    path("offices/", OfficeListView.as_view(), name="office-list"),
]
