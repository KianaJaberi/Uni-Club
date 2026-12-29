from datetime import timedelta

import pytest
from django.contrib.auth import authenticate, get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts import selectors
from apps.accounts.models import User, VerificationCode
from apps.accounts.validators import ELEVEN_DIGITS_LENGTH, ELEVEN_DIGITS_REGEX

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"username": "", "email": "a@example.com", "student_number": "10000000001", "password": "pw"}, "username"),
        ({"username": "u", "email": "", "student_number": "10000000001", "password": "pw"}, "email"),
        ({"username": "u", "email": "a@example.com", "student_number": "", "password": "pw"}, "student number"),
        ({"username": "u", "email": "a@example.com", "student_number": "10000000001", "password": ""}, "password"),
    ],
)
def test_create_user_requires_fields(kwargs, message):
    with pytest.raises(ValueError, match=message):
        User.objects.create_user(**kwargs)


def test_create_user_hashes_password_and_normalizes_email():
    user = User.objects.create_user(
        "student1", "Student@EXAMPLE.COM", "10000000001", "StrongPass123!"
    )
    assert user.email == "Student@example.com"
    assert user.password != "StrongPass123!"
    assert user.check_password("StrongPass123!")
    assert authenticate(username="student1", password="StrongPass123!") == user
    assert user.is_active
    assert not user.is_staff
    assert not user.is_superuser
    assert user.created_at is not None
    assert user.updated_at is not None


def test_create_superuser_sets_admin_flags():
    admin = User.objects.create_superuser(
        "admin", "admin@example.com", "10000000002", "StrongPass123!"
    )
    assert admin.is_staff
    assert admin.is_superuser
    assert admin.check_password("StrongPass123!")


@pytest.mark.parametrize("flag", ["is_staff", "is_superuser"])
def test_create_superuser_rejects_false_admin_flag(flag):
    with pytest.raises(ValueError, match="Superuser must have"):
        User.objects.create_superuser(
            "admin", "admin@example.com", "10000000002", "pw", **{flag: False}
        )


def test_user_defaults_and_str():
    user = User.objects.create_user("u", "u@example.com", "10000000001", "pw")
    assert str(user) == "u"
    assert user.phone_number is None
    assert user.profile_image.name is None
    assert not user.is_email_verified
    assert not user.two_factor_enabled
    assert user.get_short_name() == ""
    assert user.get_full_name() == ""


def test_user_full_clean_validators():
    user = User(username="valid", email="valid@example.com", student_number="123")
    user.set_password("StrongPass123!")
    with pytest.raises(ValidationError) as exc_info:
        user.full_clean()
    assert "student_number" in exc_info.value.message_dict

    user.student_number = "10000000001"
    user.phone_number = "12345"
    with pytest.raises(ValidationError) as exc_info:
        user.full_clean()
    assert "phone_number" in exc_info.value.message_dict

    user.phone_number = "09123456789"
    user.email = "not-an-email"
    with pytest.raises(ValidationError) as exc_info:
        user.full_clean()
    assert "email" in exc_info.value.message_dict

    user.email = "valid@example.com"
    user.full_clean()


@pytest.mark.parametrize(
    "duplicate",
    [
        {"username": "u"},
        {"email": "u@example.com"},
        {"student_number": "10000000001"},
    ],
)
def test_user_unique_fields(duplicate):
    User.objects.create_user("u", "u@example.com", "10000000001", "pw")
    data = {
        "username": "other",
        "email": "other@example.com",
        "student_number": "10000000002",
        "password": "pw",
    }
    data.update(duplicate)
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create_user(**data)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("student_number", "abc"),
        ("student_number", "123"),
        ("phone_number", "12345"),
        ("phone_number", "1234567890a"),
    ],
)
def test_user_eleven_digit_db_constraints(user, field, value):
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.filter(pk=user.pk).update(**{field: value})


def test_eleven_digits_rule_constants():
    assert ELEVEN_DIGITS_LENGTH == 11
    assert ELEVEN_DIGITS_REGEX == r"^[0-9]{11}$"


def test_verification_code(user):
    expires_at = timezone.now() + timedelta(hours=1)
    code = VerificationCode.objects.create(
        user=user,
        code_hash="hashed-code",
        purpose=VerificationCode.Purpose.EMAIL_VERIFICATION,
        expires_at=expires_at,
    )
    assert code.is_used is False
    assert str(code) == f"{user} - {code.purpose}"
    assert code.created_at is not None
    assert code.updated_at is not None


def test_user_selectors(user):
    assert selectors.get_user_by_id(user.pk) == user
    assert selectors.get_user_by_username(user.username) == user
    assert selectors.get_user_by_student_number(user.student_number) == user
    assert selectors.get_user_by_email(user.email) == user
    assert user in selectors.list_active_users()
    assert selectors.get_user_by_id(-1) is None

    user.is_active = False
    user.save()
    assert user not in selectors.list_active_users()


def test_active_verification_code_selector(user):
    code = VerificationCode.objects.create(
        user=user,
        code_hash="hashed-code",
        purpose=VerificationCode.Purpose.TWO_FACTOR_LOGIN,
        expires_at=timezone.now() + timedelta(minutes=10),
    )
    assert (
        selectors.get_active_verification_code(
            user, code.purpose, "hashed-code"
        )
        == code
    )
    assert (
        selectors.get_active_verification_code(user, code.purpose, "wrong")
        is None
    )

    code.is_used = True
    code.save()
    assert (
        selectors.get_active_verification_code(
            user, code.purpose, "hashed-code"
        )
        is None
    )

    code.is_used = False
    code.expires_at = timezone.now() - timedelta(minutes=1)
    code.save()
    assert (
        selectors.get_active_verification_code(
            user, code.purpose, "hashed-code"
        )
        is None
    )


def test_auth_user_model_is_custom():
    assert get_user_model() is User
    assert User.USERNAME_FIELD == "username"
    assert User.REQUIRED_FIELDS == ["email", "student_number"]
