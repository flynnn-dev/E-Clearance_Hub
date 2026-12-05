from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Hub account.

    Administrators are not tied to one office. Staff must belong to exactly
    one office. Students keep assigned_office empty and see only their own
    records once clearance data exists.
    """

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Administrator"
        STAFF = "STAFF", "Staff"
        STUDENT = "STUDENT", "Student"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
    )
    assigned_office = models.ForeignKey(
        "offices.Office",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="staff_members",
    )
    student_record = models.OneToOneField(
        "students.Student",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="account",
    )

    def __str__(self) -> str:
        return self.username
