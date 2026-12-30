from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.events.models import Event
from apps.registrations import selectors
from apps.registrations.models import Registration

pytestmark = pytest.mark.django_db


def test_registration_lookup_and_filters(user, event, registration):
    other_user = get_user_model().objects.create_user(
        "member2", "member2@example.com", "10000000002", "pw"
    )
    confirmed = Registration.objects.create(
        user=other_user, event=event, status=Registration.Status.CONFIRMED
    )
    other_event = Event.objects.create(
        association=event.association,
        title="Another Event",
        location="Hall",
        start_datetime=timezone.now() + timedelta(days=5),
        end_datetime=timezone.now() + timedelta(days=6),
        capacity=5,
    )
    cancelled = Registration.objects.create(
        user=other_user, event=other_event, status=Registration.Status.CANCELLED
    )

    assert selectors.get_registration_by_id(registration.pk) == registration
    assert selectors.get_confirmed_registration(other_user, event) == confirmed
    assert selectors.get_confirmed_registration(user, event) is None
    assert selectors.get_active_registration(user, event) == registration

    assert registration in selectors.list_registrations_by_status(
        Registration.Status.PENDING, event=event
    )
    assert confirmed in selectors.list_confirmed_registrations(event)
    assert registration in selectors.list_pending_registrations(event)
    assert set(selectors.list_confirmed_attendees(event)) == {other_user}
    assert selectors.list_user_registered_events(other_user).get() == event
    assert event in selectors.list_user_registered_events(
        user, status=Registration.Status.PENDING
    )
    assert selectors.count_registrations(event) == 2
    assert selectors.count_confirmed_registrations(event) == 1
    assert selectors.count_user_registrations(other_user) == 2
    assert selectors.count_user_registrations(user, Registration.Status.PENDING) == 1
    assert selectors.has_active_registration(user, event)
    assert not selectors.has_confirmed_registration(user, event)
    assert selectors.has_confirmed_registration(other_user, event)
    assert cancelled in selectors.list_registrations_by_status(
        Registration.Status.CANCELLED
    )


def test_expired_reservations_and_capacity(user, event, registration):
    now = timezone.now()
    Registration.objects.filter(pk=registration.pk).update(
        expires_at=now - timedelta(minutes=5)
    )
    other_user = get_user_model().objects.create_user(
        "member2", "member2@example.com", "10000000002", "pw"
    )
    confirmed = Registration.objects.create(
        user=other_user, event=event, status=Registration.Status.CONFIRMED
    )

    assert selectors.list_expired_pending_registrations(now=now).get() == registration
    assert not selectors.list_expired_pending_registrations(
        now=now - timedelta(minutes=10)
    ).exists()
    assert selectors.get_available_capacity(event) == 9
    assert not selectors.is_event_full(event)

    Event.objects.filter(pk=event.pk).update(capacity=1)
    event.refresh_from_db()
    assert selectors.get_available_capacity(event) == 0
    assert selectors.is_event_full(event)
    assert confirmed in selectors.list_confirmed_registrations(event)
