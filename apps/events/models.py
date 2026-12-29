from django.conf import settings
from django.db import models
from django.db.models import F, Q

from common.mixins import TimeStampedModel


class Event(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"
        CANCELLED = "CANCELLED", "Cancelled"
        COMPLETED = "COMPLETED", "Completed"

    association = models.ForeignKey(
        "associations.Association", on_delete=models.CASCADE, related_name="events"
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="events/images/", null=True, blank=True)
    location = models.CharField(max_length=200)
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    registration_start = models.DateTimeField(null=True, blank=True)
    registration_end = models.DateTimeField(null=True, blank=True)
    capacity = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_events",
    )

    class Meta:
        ordering = ("-start_datetime",)
        constraints = [
            models.CheckConstraint(
                condition=Q(end_datetime__gt=F("start_datetime")),
                name="event_valid_datetimes",
            ),
            models.CheckConstraint(
                condition=(
                    Q(registration_start__isnull=True)
                    | Q(registration_end__isnull=True)
                    | Q(registration_end__gt=F("registration_start"))
                ),
                name="event_valid_registration_window",
            ),
            models.CheckConstraint(
                condition=Q(capacity__gt=0),
                name="event_positive_capacity",
            ),
        ]
        indexes = [
            models.Index(fields=["association", "status", "start_datetime"]),
            models.Index(fields=["status", "start_datetime"]),
        ]

    def __str__(self):
        return self.title
