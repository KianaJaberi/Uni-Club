from django.db.models import Q
from django.utils import timezone

from common.db import filter_optional, get_or_none

from .models import User, VerificationCode


def get_user_by_id(user_id):
    return get_or_none(User, pk=user_id)


def get_user_by_username(username):
    return get_or_none(User, username=username)


def get_user_by_student_number(student_number):
    return get_or_none(User, student_number=student_number)


def get_user_by_email(email):
    return get_or_none(User, email=email)


def get_user_by_identifier(identifier):
    if not identifier:
        return None
    return User.objects.filter(
        Q(username=identifier)
        | Q(email__iexact=identifier)
        | Q(student_number=identifier)
    ).first()


def user_exists(*, exclude_pk=None, **filters):
    queryset = filter_optional(User.objects.all(), **filters)
    if exclude_pk is not None:
        queryset = queryset.exclude(pk=exclude_pk)
    return queryset.exists()


def is_username_taken(username, *, exclude_pk=None):
    return user_exists(username=username, exclude_pk=exclude_pk)


def is_email_taken(email, *, exclude_pk=None):
    return user_exists(email__iexact=email, exclude_pk=exclude_pk)


def is_student_number_taken(student_number, *, exclude_pk=None):
    return user_exists(student_number=student_number, exclude_pk=exclude_pk)


def list_active_users():
    return User.objects.filter(is_active=True)


def list_inactive_users():
    return User.objects.filter(is_active=False)


def list_staff_users():
    return User.objects.filter(is_active=True, is_staff=True)


def list_superusers():
    return User.objects.filter(is_active=True, is_superuser=True)


def list_verified_users():
    return User.objects.filter(is_active=True, is_email_verified=True)


def list_unverified_users():
    return User.objects.filter(is_active=True, is_email_verified=False)


def list_two_factor_users():
    return User.objects.filter(is_active=True, two_factor_enabled=True)


def search_users(query):
    if not query:
        return User.objects.none()
    return User.objects.filter(is_active=True).filter(
        Q(username__icontains=query)
        | Q(first_name__icontains=query)
        | Q(last_name__icontains=query)
        | Q(email__icontains=query)
        | Q(student_number__icontains=query)
    )


def count_active_users():
    return list_active_users().count()


def get_active_verification_code(user, purpose, code_hash):
    return get_or_none(
        VerificationCode,
        user=user,
        purpose=purpose,
        code_hash=code_hash,
        is_used=False,
        expires_at__gt=timezone.now(),
    )


def get_latest_verification_code(user, purpose=None):
    queryset = VerificationCode.objects.filter(user=user)
    return filter_optional(queryset, purpose=purpose).first()


def list_verification_codes(user, purpose=None, is_used=None):
    queryset = VerificationCode.objects.filter(user=user)
    return filter_optional(queryset, purpose=purpose, is_used=is_used)


def list_active_verification_codes(user=None, purpose=None, now=None):
    now = timezone.now() if now is None else now
    queryset = VerificationCode.objects.filter(is_used=False, expires_at__gt=now)
    return filter_optional(queryset, user=user, purpose=purpose)


def list_expired_verification_codes(now=None):
    now = timezone.now() if now is None else now
    return VerificationCode.objects.filter(is_used=False, expires_at__lte=now)


def has_active_verification_code(user, purpose, code_hash):
    return get_active_verification_code(user, purpose, code_hash) is not None
