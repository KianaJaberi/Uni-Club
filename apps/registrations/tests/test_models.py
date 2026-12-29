import pytest
from django.db import IntegrityError, transaction

from apps.registrations import selectors
from apps.registrations.models import Registration

pytestmark = pytest.mark.django_db


def test_registration_defaults_and_str(user, event):
    registration = Registration.objects.create(user=user, event=event)
    assert registration.status == Registration.Status.PENDING
    assert registration.reserved_at is not None
    assert registration.expires_at is None
    assert registration.registered_at is None
    assert registration.cancelled_at is None
    assert str(registration) == (
        f"{user} - {event} ({Registration.Status.PENDING})"
    )
    assert registration.created_at is not None
    assert registration.updated_at is not None


def test_registration_unique_user_and_event(user, event):
    Registration.objects.create(user=user, event=event)
    with pytest.raises(IntegrityError), transaction.atomic():
        Registration.objects.create(user=user, event=event)


def test_registration_cascade_on_user_delete(user, event):
    Registration.objects.create(user=user, event=event)
    user.delete()
    assert not Registration.objects.exists()


def test_registration_cascade_on_event_delete(user, event):
    Registration.objects.create(user=user, event=event)
    event.delete()
    assert not Registration.objects.exists()


def test_registration_selectors(user, event, registration):
    assert selectors.get_registration(user, event) == registration
    assert selectors.get_registration(user, None) is None
    assert registration in selectors.list_event_registrations(event)
    assert registration in selectors.list_event_registrations(
        event, Registration.Status.PENDING
    )
    assert not selectors.list_event_registrations(
        event, Registration.Status.CONFIRMED
    ).exists()
    assert registration in selectors.list_user_registrations(user)

    registration.status = Registration.Status.CONFIRMED
    registration.save()
    assert registration in selectors.list_event_registrations(
        event, Registration.Status.CONFIRMED
    )
    assert registration not in selectors.list_event_registrations(
        event, Registration.Status.PENDING
    )


def test_registration_related_names(user, event, registration):
    assert registration in user.registrations.all()
    assert registration in event.registrations.all()
