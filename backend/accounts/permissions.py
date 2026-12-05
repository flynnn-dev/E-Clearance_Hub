from rest_framework.permissions import BasePermission

from accounts.models import User


class IsAdmin(BasePermission):
    """Allow only an active administrator."""

    message = "Only an administrator can do that."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role == User.Role.ADMIN
        )
