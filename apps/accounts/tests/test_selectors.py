from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts import selectors
from apps.accounts.models import VerificationCode

pytestmark = pytest.mark.django_db


def test_identifier_and_uniqueness_queries(user):
    assert selectors.get_user_by_identifier(user.username) == user
    assert selectors.get_user_by_identifier(user.email.upper()) == user
    assert selectors.get_user_by_identifier(user.student_number) == user
    assert selectors.get_user_by_identifier("") is None
    assert selectors.get_user_by_identifier("unknown") is None

    assert selectors.user_exists(email=user.email)
    assert not selectors.user_exists(email="missing@example.com")
    assert not selectors.user_exists(email=user.email, exclude_pk=user.pk)
    assert selectors.is_username_taken(user.username)
    assert selectors.is_email_taken(user.email.upper())
    assert selectors.is_student_number_taken(user.student_number)
    assert not selectors.is_email_taken(user.email, exclude_pk=user.pk)


def test_user_filter_and_search_queries(user):
    assert user in selectors.list_active_users()
    assert user not in selectors.list_inactive_users()
    assert selectors.count_active_users() == 1

    user.first_name = "Ada"
    user.last_name = "Lovelace"
    user.is_staff = True
    user.is_superuser = True
    user.is_email_verified = True
    user.two_factor_enabled = True
    user.save()

    assert user in selectors.list_staff_users()
    assert user in selectors.list_superusers()
    assert user in selectors.list_verified_users()
    assert user not in selectors.list_unverified_users()
    assert user in selectors.list_two_factor_users()
    assert user in selectors.search_users("lovelace")
    assert user in selectors.search_users(user.student_number)
    assert not selectors.search_users("").exists()
    assert not selectors.search_users("nobody").exists()

    user.is_active = False
    user.save()
    assert user not in selectors.list_active_users()
    assert user in selectors.list_inactive_users()
    assert selectors.count_active_users() == 0
    assert not selectors.search_users("lovelace").exists()


def test_verification_code_queries(user):
    now = timezone.now()
    future = now + timedelta(minutes=10)
    past = now - timedelta(minutes=10)

    active = VerificationCode.objects.create(
        user=user,
        code_hash="active",
        purpose=VerificationCode.Purpose.EMAIL_VERIFICATION,
        expires_at=future,
    )
    used = VerificationCode.objects.create(
        user=user,
        code_hash="used",
        purpose=VerificationCode.Purpose.EMAIL_VERIFICATION,
        expires_at=future,
        is_used=True,
    )
    expired = VerificationCode.objects.create(
        user=user,
        code_hash="expired",
        purpose=VerificationCode.Purpose.TWO_FACTOR_LOGIN,
        expires_at=past,
    )

    assert selectors.get_latest_verification_code(user) == expired
    assert (
        selectors.get_latest_verification_code(
            user, VerificationCode.Purpose.EMAIL_VERIFICATION
        )
        == used
    )
    assert selectors.list_verification_codes(user).count() == 3
    assert selectors.list_verification_codes(user, is_used=False).count() == 2
    assert (
        selectors.list_verification_codes(
            user, purpose=VerificationCode.Purpose.TWO_FACTOR_LOGIN
        ).get()
        == expired
    )
    assert list(selectors.list_active_verification_codes()) == [active]
    assert active in selectors.list_active_verification_codes(
        user, VerificationCode.Purpose.EMAIL_VERIFICATION
    )
    assert not selectors.list_active_verification_codes(now=future).exists()
    assert list(selectors.list_expired_verification_codes(now=now)) == [expired]
    assert selectors.has_active_verification_code(
        user, active.purpose, active.code_hash
    )
    assert not selectors.has_active_verification_code(
        user, active.purpose, "wrong-hash"
    )
