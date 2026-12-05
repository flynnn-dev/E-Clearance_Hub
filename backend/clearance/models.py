from django.conf import settings
from django.db import models


class OfficeClearance(models.Model):
    """One office's decision for one student."""

    class Status(models.TextChoices):
        CLEARED = "CLEARED", "Cleared"
        HOLD = "HOLD", "Hold"
        PENDING = "PENDING", "Pending"

    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="office_clearances",
    )
    office = models.ForeignKey(
        "offices.Office",
        on_delete=models.PROTECT,
        related_name="clearances",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    hold_reason = models.CharField(max_length=200, blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="clearance_updates",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["student", "office"], name="one_clearance_per_office"),
        ]
        ordering = ["office__office_name"]

    def __str__(self) -> str:
        return f"{self.student_id} {self.office_id} {self.status}"


class OverallClearance(models.Model):
    """Calculated status for the whole student. Recalculated after every office change."""

    student = models.OneToOneField(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="overall",
    )
    status = models.CharField(
        max_length=20,
        choices=OfficeClearance.Status.choices,
        default=OfficeClearance.Status.PENDING,
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.student_id} {self.status}"


class ClearanceEvent(models.Model):
    """History row. The current office row can change; these rows stay."""

    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="clearance_events",
    )
    office = models.ForeignKey(
        "offices.Office",
        on_delete=models.PROTECT,
        related_name="clearance_events",
    )
    previous_status = models.CharField(max_length=20, choices=OfficeClearance.Status.choices)
    new_status = models.CharField(max_length=20, choices=OfficeClearance.Status.choices)
    hold_reason = models.CharField(max_length=200, blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="clearance_events",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"{self.student_id} {self.previous_status} -> {self.new_status}"


class ClearancePeriod(models.Model):
    """Active clearance window with a working-day deadline computed via Nager.Date."""

    name = models.CharField(max_length=120)
    start_date = models.DateField()
    working_days = models.PositiveIntegerField(default=10)
    calculated_deadline = models.DateField()
    holidays_available = models.BooleanField(default=True)
    warning = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="clearance_periods",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-id"]

    def __str__(self) -> str:
        return f"{self.name} ({self.calculated_deadline})"


class StudentAffairsRecord(models.Model):
    """Manual Student Affairs requirement entry recorded through the Hub web UI."""

    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="student_affairs_records",
    )
    requirement_type = models.CharField(max_length=100)
    description = models.CharField(max_length=255)
    status = models.CharField(
        max_length=20,
        choices=OfficeClearance.Status.choices,
        default=OfficeClearance.Status.PENDING,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="student_affairs_entries",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"{self.student_id} {self.requirement_type} ({self.status})"
