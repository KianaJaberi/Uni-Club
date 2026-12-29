from django.utils import timezone

from common.db import get_or_none

from .models import User, VerificationCode


def get_user_by_id(user_id):
    return get_or_none(User, pk=user_id)


def get_user_by_username(username):
    return get_or_none(User, username=username)


def get_user_by_student_number(student_number):
    return get_or_none(User, student_number=student_number)


def get_user_by_email(email):
    return get_or_none(User, email=email)


def list_active_users():
    return User.objects.filter(is_active=True)


def get_active_verification_code(user, purpose, code_hash):
    return get_or_none(
        VerificationCode,
        user=user,
        purpose=purpose,
        code_hash=code_hash,
        is_used=False,
        expires_at__gt=timezone.now(),
    )
