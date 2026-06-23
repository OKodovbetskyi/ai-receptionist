from django.db import models


class Conversation(models.Model):
    """The full message history for one chat session, stored exactly as the
    Anthropic Messages API expects it (a list of message dicts), so we can
    replay it on every turn. The API is stateless — we keep the state."""

    session_id = models.CharField(max_length=64, unique=True, db_index=True)
    transcript = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Conversation {self.session_id}"


class ServiceRequest(models.Model):
    """A callback/job request, created when Claude calls the
    log_service_request tool during a conversation."""

    class Urgency(models.TextChoices):
        EMERGENCY = "emergency", "Emergency"
        URGENT = "urgent", "Urgent"
        ROUTINE = "routine", "Routine"

    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=40)
    address = models.CharField(max_length=300, blank=True)
    issue = models.TextField()
    urgency = models.CharField(
        max_length=20, choices=Urgency, default=Urgency.ROUTINE
    )
    preferred_window = models.CharField(max_length=200, blank=True)
    session_id = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"[{self.urgency}] {self.name} — {self.issue[:40]}"
