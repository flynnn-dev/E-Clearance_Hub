from django.urls import path

from accounts.views import UserAssignmentView, UserListCreateView, login_view, logout_view, me_view

urlpatterns = [
    path("auth/login/", login_view, name="login"),
    path("auth/logout/", logout_view, name="logout"),
    path("auth/me/", me_view, name="me"),
    path("users/", UserListCreateView.as_view(), name="user-list"),
    path("users/<int:pk>/", UserAssignmentView.as_view(), name="user-assignment"),
]
