from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q

from common.mixins import TimeStampedModel

from .managers import UserManager
from .validators import (
    ELEVEN_DIGITS_LENGTH,
    ELEVEN_DIGITS_REGEX,
    validate_eleven_digits,
)


class User(AbstractUser, TimeStampedModel):
    email = models.EmailField(unique=True)
    student_number = models.CharField(
        max_length=ELEVEN_DIGITS_LENGTH,
        unique=True,
        validators=[validate_eleven_digits],
        verbose_name="student number",
    )
    phone_number = models.CharField(
        max_length=ELEVEN_DIGITS_LENGTH,
        null=True,
        blank=True,
        validators=[validate_eleven_digits],
    )
    profile_image = models.ImageField(
        upload_to="users/profiles/", null=True, blank=True
    )
    is_email_verified = models.BooleanField(default=False)
    two_factor_enabled = models.BooleanField(default=False)

    REQUIRED_FIELDS = ["email", "student_number"]

    objects = UserManager()

    class Meta:
        verbose_name = "user"
        verbose_name_plural = "users"
        ordering = ("-created_at",)
        constraints = [
            models.CheckConstraint(
                condition=Q(student_number__regex=ELEVEN_DIGITS_REGEX),
                name="user_student_number_11_digits",
            ),
            models.CheckConstraint(
                condition=Q(phone_number__isnull=True)
                | Q(phone_number__regex=ELEVEN_DIGITS_REGEX),
                name="user_phone_number_11_digits",
            ),
        ]


class VerificationCode(TimeStampedModel):
    class Purpose(models.TextChoices):
        EMAIL_VERIFICATION = "EMAIL_VERIFICATION", "Email verification"
        TWO_FACTOR_LOGIN = "TWO_FACTOR_LOGIN", "Two-factor login"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="verification_codes",
    )
    code_hash = models.CharField(max_length=128)
    purpose = models.CharField(max_length=32, choices=Purpose.choices)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    class Meta:
        indexes = [
            models.Index(fields=["user", "purpose", "expires_at"]),
        ]
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.user} - {self.purpose}"
