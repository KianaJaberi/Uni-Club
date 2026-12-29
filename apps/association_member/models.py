from django.conf import settings
from django.db import models
from django.db.models import F, Q

from common.mixins import TimeStampedModel


class AssociationMember(TimeStampedModel):
    class MembershipRole(models.TextChoices):
        SECRETARY = "SECRETARY", "Secretary"
        VICE_SECRETARY = "VICE_SECRETARY", "Vice Secretary"
        MEMBER = "MEMBER", "Member"

    association = models.ForeignKey(
        "associations.Association", on_delete=models.CASCADE, related_name="members"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="association_memberships",
    )
    membership_role = models.CharField(
        max_length=32,
        choices=MembershipRole.choices,
        default=MembershipRole.MEMBER,
    )
    is_active = models.BooleanField(default=True)
    join_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-join_date",)
        constraints = [
            models.UniqueConstraint(
                fields=["association", "user"],
                name="uniq_association_member",
            ),
            models.CheckConstraint(
                condition=Q(end_date__isnull=True) | Q(end_date__gte=F("join_date")),
                name="association_member_valid_dates",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "is_active"]),
        ]

    def __str__(self):
        return f"{self.user} in {self.association} ({self.membership_role})"
