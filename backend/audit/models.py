from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """Server-written record of a sign-in, clearance decision, or import.

    Passwords and tokens are never stored here. The username is copied so the
    row still names the account after that account is removed.
    """

    class Action(models.TextChoices):
        LOGIN = "LOGIN", "Sign in"
        LOGIN_FAILED = "LOGIN_FAILED", "Sign-in rejected"
        LOGOUT = "LOGOUT", "Sign out"
        CLEARANCE = "CLEARANCE", "Clearance"
        IMPORT = "IMPORT", "Import"
        REPORT = "REPORT", "Report"
        SLIP = "SLIP", "Clearance slip"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_logs",
    )
    actor_username = models.CharField(max_length=150, blank=True)
    actor_role = models.CharField(max_length=20, blank=True)
    action = models.CharField(max_length=20, choices=Action.choices)
    target = models.CharField(max_length=200)
    detail = models.CharField(max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["action", "created_at"])]

    def __str__(self) -> str:
        return f"{self.action} {self.actor_username} {self.target}"
