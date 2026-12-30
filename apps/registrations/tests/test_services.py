from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts.models import User
from apps.registrations import services
from apps.registrations.models import Registration

pytestmark = pytest.mark.django_db


def test_registration_crud(user, event):
    registration = services.create_registration(user=user, event=event)
    assert Registration.objects.filter(pk=registration.pk).exists()
    assert registration.status == Registration.Status.PENDING

    services.update_registration(
        registration, status=Registration.Status.CONFIRMED, cancelled_at=None
    )
    registration.refresh_from_db()
    assert registration.status == Registration.Status.CONFIRMED
    assert registration.user == user

    deleted, _ = services.delete_registration(registration)
    assert deleted == 1
    assert not Registration.objects.filter(pk=registration.pk).exists()


def test_registration_bulk_writes(user, event, registration):
    other_user = get_user_model().objects.create_user(
        "member2", "member2@example.com", "10000000002", "pw"
    )
    services.create_registration(user=other_user, event=event)

    assert (
        services.update_registration_rows(
            Registration.objects.all(), status=Registration.Status.CANCELLED
        )
        == 2
    )
    assert not Registration.objects.filter(status=Registration.Status.PENDING).exists()

    deleted, _ = services.delete_registration_rows(Registration.objects.all())
    assert deleted == 2
    assert not Registration.objects.exists()


@pytest.mark.parametrize(
    "overrides",
    [
        {"status": "INVALID"},
        {"reserved_at": timezone.now()},
        {"unknown": 1},
    ],
)
def test_create_registration_validates_fields(user, event, overrides):
    fields = {"user": user, "event": event}
    fields.update(overrides)
    with pytest.raises(ValidationError):
        services.create_registration(**fields)
    assert not Registration.objects.exists()


def test_create_registration_requires_relations():
    with pytest.raises(ValidationError):
        services.create_registration()


def test_create_registration_rejects_duplicate(user, event):
    services.create_registration(user=user, event=event)
    with pytest.raises(ValidationError):
        services.create_registration(user=user, event=event)
    assert Registration.objects.count() == 1


def test_update_registration_validates_status(registration):
    with pytest.raises(ValidationError):
        services.update_registration(registration, status="INVALID")
    with pytest.raises(ValidationError):
        services.update_registration(registration, unknown=True)
    registration.refresh_from_db()
    assert registration.status == Registration.Status.PENDING


def test_registration_bulk_update_validates_rows(registration):
    with pytest.raises(ValidationError):
        services.update_registration_rows(Registration.objects.all(), status="INVALID")
    assert Registration.objects.get().status == Registration.Status.PENDING


def test_delete_registration_rows_rejects_wrong_model(user):
    with pytest.raises(ValidationError):
        services.delete_registration_rows(User.objects.all())
    assert User.objects.filter(pk=user.pk).exists()


def test_registration_flow_actions(user, event):
    registration = services.register_for_event(user, event)
    assert registration.status == Registration.Status.PENDING

    services.confirm_registration(registration)
    registration.refresh_from_db()
    assert registration.status == Registration.Status.CONFIRMED
    assert registration.registered_at is not None

    services.cancel_registration(registration)
    registration.refresh_from_db()
    assert registration.status == Registration.Status.CANCELLED
    assert registration.cancelled_at is not None


def test_expire_pending_registrations(user, event):
    services.create_registration(
        user=user,
        event=event,
        expires_at=timezone.now() - timedelta(minutes=1),
    )
    assert services.expire_pending_registrations() == 1
    assert Registration.objects.get().status == Registration.Status.EXPIRED
