from django.contrib.auth.models import AbstractUser, UserManager
from django.core.exceptions import ValidationError
from django.db import models


class HubUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", User.Role.ADMIN)
        extra_fields.setdefault("office", None)
        if extra_fields.get("role") != User.Role.ADMIN:
            raise ValueError("A superuser must use the admin role.")
        if extra_fields.get("office") is not None:
            raise ValueError("A superuser is not assigned to an office.")
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    """Login account. A student profile is a separate record added in Phase 3."""

    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        STAFF = "staff", "Staff"
        ADMIN = "admin", "Administrator"

    role = models.CharField(max_length=20, choices=Role.choices)
    office = models.ForeignKey(
        "offices.Office",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="staff_members",
    )
    updated_at = models.DateTimeField(auto_now=True)

    objects = HubUserManager()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(role="staff", office__isnull=False)
                    | (
                        models.Q(role__in=["student", "admin"])
                        & models.Q(office__isnull=True)
                    )
                ),
                name="user_staff_office_assignment",
            )
        ]

    def clean(self):
        super().clean()
        if self.role == self.Role.STAFF and self.office_id is None:
            raise ValidationError({"office": "Staff accounts must be assigned to one office."})
        if self.role != self.Role.STAFF and self.office_id is not None:
            raise ValidationError({"office": "Only staff accounts are assigned to an office."})
