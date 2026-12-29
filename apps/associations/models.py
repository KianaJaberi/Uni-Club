from django.conf import settings
from django.db import models

from common.mixins import TimeStampedModel


class Association(TimeStampedModel):
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    logo = models.ImageField(upload_to="associations/logos/", null=True, blank=True)
    is_active = models.BooleanField(default=True)
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_associations",
    )

    class Meta:
        verbose_name_plural = "associations"
        ordering = ("name",)
        indexes = [
            models.Index(fields=["is_active", "name"]),
        ]

    def __str__(self):
        return self.name
