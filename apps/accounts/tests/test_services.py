from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts import services
from apps.accounts.models import User, VerificationCode

pytestmark = pytest.mark.django_db


def test_user_crud():
    user = services.create_user(
        username="newuser",
        email="new@example.com",
        student_number="10000000009",
        password="plain-value",
    )
    assert User.objects.filter(pk=user.pk).exists()
    assert user.password != "plain-value"
    assert user.check_password("plain-value")

    services.update_user(user, first_name="Ada", is_staff=True, password="NewPass123!")
    user.refresh_from_db()
    assert user.first_name == "Ada"
    assert user.is_staff
    assert user.username == "newuser"
    assert user.password != "NewPass123!"
    assert user.check_password("NewPass123!")

    with pytest.raises(ValidationError):
        services.update_user(user, password="")
    user.refresh_from_db()
    assert user.check_password("NewPass123!")

    deleted, _ = services.delete_user(user)
    assert deleted == 1
    assert not User.objects.filter(pk=user.pk).exists()


def test_user_bulk_writes(user):
    second = User.objects.create_user(
        "second", "second@example.com", "10000000002", "pw"
    )
    assert (
        services.update_user_rows(
            User.objects.filter(pk__in=[user.pk, second.pk]), is_active=False
        )
        == 2
    )
    assert not User.objects.filter(is_active=True).exists()

    deleted, _ = services.delete_user_rows(User.objects.all())
    assert deleted == 2
    assert not User.objects.exists()


def test_verification_code_crud(user):
    code = services.create_verification_code(
        user=user,
        code_hash="hashed-code",
        purpose=VerificationCode.Purpose.EMAIL_VERIFICATION,
        expires_at=timezone.now() + timedelta(minutes=5),
    )
    assert VerificationCode.objects.filter(pk=code.pk).exists()

    services.update_verification_code(code, is_used=True)
    code.refresh_from_db()
    assert code.is_used
    assert code.code_hash == "hashed-code"

    deleted, _ = services.delete_verification_code(code)
    assert deleted == 1
    assert not VerificationCode.objects.exists()


def test_verification_code_bulk_writes(user):
    now = timezone.now()
    services.create_verification_code(
        user=user,
        code_hash="code-1",
        purpose=VerificationCode.Purpose.EMAIL_VERIFICATION,
        expires_at=now + timedelta(minutes=5),
    )
    services.create_verification_code(
        user=user,
        code_hash="code-2",
        purpose=VerificationCode.Purpose.TWO_FACTOR_LOGIN,
        expires_at=now + timedelta(minutes=5),
    )

    assert (
        services.update_verification_code_rows(
            VerificationCode.objects.all(), is_used=True
        )
        == 2
    )
    deleted, _ = services.delete_verification_code_rows(
        VerificationCode.objects.filter(is_used=True)
    )
    assert deleted == 2
    assert not VerificationCode.objects.exists()


@pytest.mark.parametrize(
    "fields",
    [
        {
            "username": "",
            "email": "a@example.com",
            "student_number": "10000000001",
            "password": "pw",
        },
        {
            "username": "u",
            "email": "not-an-email",
            "student_number": "10000000001",
            "password": "pw",
        },
        {
            "username": "u",
            "email": "a@example.com",
            "student_number": "123",
            "password": "pw",
        },
        {
            "username": "u",
            "email": "a@example.com",
            "student_number": "10000000001",
            "password": "pw",
            "phone_number": "123",
        },
        {"username": "u", "email": "a@example.com", "student_number": "10000000001"},
        {
            "username": "u",
            "email": "a@example.com",
            "student_number": "10000000001",
            "password": "pw",
            "unknown": 1,
        },
        {
            "username": "u",
            "email": "a@example.com",
            "student_number": "10000000001",
            "password": "pw",
            "created_at": timezone.now(),
        },
    ],
)
def test_create_user_validates_fields(fields):
    with pytest.raises(ValidationError):
        services.create_user(**fields)
    assert not User.objects.filter(username=fields.get("username")).exists()


@pytest.mark.parametrize(
    "fields",
    [
        {
            "username": "testuser",
            "email": "other@example.com",
            "student_number": "10000000002",
            "password": "pw",
        },
        {
            "username": "other",
            "email": "TEST@EXAMPLE.COM",
            "student_number": "10000000002",
            "password": "pw",
        },
        {
            "username": "other",
            "email": "other@example.com",
            "student_number": "10000000001",
            "password": "pw",
        },
    ],
)
def test_create_user_validates_uniqueness(user, fields):
    with pytest.raises(ValidationError):
        services.create_user(**fields)


def test_update_user_validates_state(user):
    other = services.create_user(
        username="other",
        email="other@example.com",
        student_number="10000000002",
        password="pw",
    )
    with pytest.raises(ValidationError):
        services.update_user(other, email="TEST@EXAMPLE.COM")
    with pytest.raises(ValidationError):
        services.update_user(other, student_number="123")
    with pytest.raises(ValidationError):
        services.update_user(other, bogus_field=True)

    services.update_user(other, email="OTHER@EXAMPLE.COM")
    other.refresh_from_db()
    assert other.email == "OTHER@example.com"


def test_user_bulk_update_validates_rows(user):
    other = services.create_user(
        username="other",
        email="other@example.com",
        student_number="10000000002",
        password="pw",
    )
    with pytest.raises(ValidationError):
        services.update_user_rows(User.objects.all(), student_number="123")
    with pytest.raises(ValidationError):
        services.update_user_rows(User.objects.all(), username="same")
    assert user.student_number == "10000000001"
    assert other.username == "other"

    assert services.update_user_rows(
        User.objects.filter(pk=user.pk), email="NEW@EXAMPLE.COM"
    )
    user.refresh_from_db()
    assert user.email == "NEW@example.com"

    with pytest.raises(ValidationError):
        services.update_user_rows(
            User.objects.filter(pk=user.pk), email="OTHER@EXAMPLE.COM"
        )

    with pytest.raises(ValidationError):
        services.update_user_rows(User.objects.all(), password="NewPass123!")
    assert user.check_password("TestPass123!")


def test_delete_user_rows_rejects_wrong_model(user):
    services.create_verification_code(
        user=user,
        code_hash="hashed-code",
        purpose=VerificationCode.Purpose.EMAIL_VERIFICATION,
        expires_at=timezone.now() + timedelta(minutes=5),
    )
    with pytest.raises(ValidationError):
        services.delete_user_rows(VerificationCode.objects.all())
    assert VerificationCode.objects.count() == 1


@pytest.mark.parametrize(
    "fields",
    [
        {
            "user": None,
            "code_hash": "",
            "purpose": VerificationCode.Purpose.EMAIL_VERIFICATION,
            "expires_at": timezone.now(),
        },
        {
            "user": None,
            "code_hash": "c",
            "purpose": "INVALID",
            "expires_at": timezone.now(),
        },
        {
            "user": None,
            "code_hash": "c",
            "purpose": VerificationCode.Purpose.EMAIL_VERIFICATION,
        },
        {
            "user": None,
            "code_hash": "c",
            "purpose": VerificationCode.Purpose.EMAIL_VERIFICATION,
            "expires_at": timezone.now(),
            "unknown": 1,
        },
    ],
)
def test_create_verification_code_validates_fields(user, fields):
    fields["user"] = user
    with pytest.raises(ValidationError):
        services.create_verification_code(**fields)
    assert not VerificationCode.objects.exists()


def test_verification_code_bulk_update_validates_values(user):
    services.create_verification_code(
        user=user,
        code_hash="c",
        purpose=VerificationCode.Purpose.EMAIL_VERIFICATION,
        expires_at=timezone.now() + timedelta(minutes=5),
    )
    with pytest.raises(ValidationError):
        services.update_verification_code_rows(
            VerificationCode.objects.all(), purpose="INVALID"
        )
    assert (
        VerificationCode.objects.get().purpose
        == VerificationCode.Purpose.EMAIL_VERIFICATION
    )


def test_mark_email_verified(user):
    code = services.create_verification_code(
        user=user,
        code_hash="c",
        purpose=VerificationCode.Purpose.EMAIL_VERIFICATION,
        expires_at=timezone.now() + timedelta(minutes=5),
    )
    services.mark_email_verified(user, code)
    code.refresh_from_db()
    user.refresh_from_db()
    assert code.is_used is True
    assert user.is_email_verified is True
