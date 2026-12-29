from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.events import selectors
from apps.events.models import Event

pytestmark = pytest.mark.django_db


def test_event_defaults_and_str(association, user):
    now = timezone.now()
    event = Event.objects.create(
        association=association,
        title="Robotics Workshop",
        location="Lab 1",
        start_datetime=now + timedelta(days=1),
        end_datetime=now + timedelta(days=2),
        capacity=20,
        created_by=user,
    )
    assert str(event) == "Robotics Workshop"
    assert event.description == ""
    assert event.image.name is None
    assert event.registration_start is None
    assert event.registration_end is None
    assert event.status == Event.Status.DRAFT
    assert event.created_by == user
    assert event.created_at is not None
    assert event.updated_at is not None


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"end_datetime_delta": 0}, "event_valid_datetimes"),
        ({"capacity": 0}, "event_positive_capacity"),
    ],
)
def test_event_check_constraints(association, overrides, constraint):
    now = timezone.now()
    delta = overrides.pop("end_datetime_delta", 2)
    kwargs = {
        "association": association,
        "title": "Event",
        "location": "Hall",
        "start_datetime": now + timedelta(days=1),
        "end_datetime": now + timedelta(days=1 + delta),
        "capacity": 10,
    }
    kwargs.update(overrides)
    with pytest.raises(IntegrityError, match=constraint), transaction.atomic():
        Event.objects.create(**kwargs)


def test_event_registration_window_constraint(association):
    now = timezone.now()
    with pytest.raises(
        IntegrityError, match="event_valid_registration_window"
    ), transaction.atomic():
        Event.objects.create(
            association=association,
            title="Event",
            location="Hall",
            start_datetime=now + timedelta(days=3),
            end_datetime=now + timedelta(days=4),
            registration_start=now + timedelta(days=2),
            registration_end=now + timedelta(days=1),
            capacity=10,
        )


def test_event_created_by_set_null_on_user_delete(association, user):
    now = timezone.now()
    event = Event.objects.create(
        association=association,
        title="Event",
        location="Hall",
        start_datetime=now + timedelta(days=1),
        end_datetime=now + timedelta(days=2),
        capacity=10,
        created_by=user,
    )
    user.delete()
    event.refresh_from_db()
    assert event.created_by is None


def test_event_cascade_on_association_delete(event, association):
    association.delete()
    assert not Event.objects.exists()


def test_event_selectors(event, association):
    assert selectors.get_event_by_id(event.pk) == event
    assert selectors.get_event_by_id(-1) is None
    assert event in selectors.list_events_by_association(association)
    assert event in selectors.list_events_by_association(
        association, Event.Status.DRAFT
    )
    assert not selectors.list_events_by_association(
        association, Event.Status.PUBLISHED
    ).exists()
    assert not selectors.list_published_events().exists()
    assert not selectors.list_upcoming_events().exists()

    event.status = Event.Status.PUBLISHED
    event.start_datetime = timezone.now() + timedelta(days=1)
    event.save()
    assert event in selectors.list_events_by_association(
        association, Event.Status.PUBLISHED
    )
    assert event in selectors.list_published_events()
    assert event in selectors.list_upcoming_events()

    event.start_datetime = timezone.now() - timedelta(days=1)
    event.save()
    assert event not in selectors.list_upcoming_events()


def test_event_related_names(event, association, user):
    assert event in association.events.all()
    assert event in user.created_events.all()
