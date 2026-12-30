from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.associations.models import Association
from apps.events import selectors
from apps.events.models import Event
from apps.registrations.models import Registration

pytestmark = pytest.mark.django_db


def make_event(association, created_by, **overrides):
    now = timezone.now()
    kwargs = {
        "association": association,
        "title": "Workshop",
        "location": "Hall",
        "description": "Hands-on session",
        "start_datetime": now + timedelta(days=2),
        "end_datetime": now + timedelta(days=3),
        "registration_start": now - timedelta(days=1),
        "registration_end": now + timedelta(days=1),
        "capacity": 2,
        "status": Event.Status.PUBLISHED,
        "created_by": created_by,
    }
    kwargs.update(overrides)
    return Event.objects.create(**kwargs)


def test_event_status_creator_range_and_search_queries(event, association, user):
    now = timezone.now()
    draft = make_event(
        association,
        user,
        title="Draft Lecture",
        status=Event.Status.DRAFT,
        start_datetime=now + timedelta(days=5),
        end_datetime=now + timedelta(days=6),
    )
    past = make_event(
        association,
        user,
        title="Old Meetup",
        location="Garden",
        start_datetime=now - timedelta(days=5),
        end_datetime=now - timedelta(days=4),
    )
    other_association = Association.objects.create(name="Other Club")
    other_event = make_event(other_association, None, title="Other Event")

    assert draft in selectors.list_events_by_status(Event.Status.DRAFT)
    assert set(selectors.list_events_by_status(Event.Status.DRAFT, association)) == {
        event,
        draft,
    }
    assert set(selectors.list_events_by_creator(user, Event.Status.DRAFT)) == {
        event,
        draft,
    }
    assert set(selectors.list_past_events(now=now)) == {past}
    assert set(selectors.list_past_events(now=now, status=Event.Status.DRAFT)) == set()
    assert event in selectors.list_events_in_range(
        now + timedelta(days=1), now + timedelta(days=4), association
    )
    assert past not in selectors.list_events_in_range(
        now + timedelta(days=1), now + timedelta(days=4)
    )
    assert set(selectors.search_events("lecture")) == {draft}
    assert set(selectors.search_events("garden", association=association)) == {past}
    assert not selectors.search_events("").exists()
    assert selectors.count_events(association) == 3
    assert selectors.count_events(status=Event.Status.PUBLISHED) == 2
    assert selectors.event_exists(event.pk)
    assert not selectors.event_exists(-1)
    assert other_event in selectors.list_events_by_association(other_association)


def test_open_registration_and_capacity_queries(event, association, user):
    now = timezone.now()
    open_event = make_event(association, user, title="Open Event")
    closed_window = make_event(
        association,
        user,
        title="Closed Window",
        registration_start=now - timedelta(days=3),
        registration_end=now - timedelta(days=1),
    )
    draft = make_event(
        association, user, title="Unpublished", status=Event.Status.DRAFT
    )

    open_events = selectors.list_open_registration_events(association=association)
    assert set(open_events) == {open_event}
    assert set(
        selectors.list_open_registration_events(now=now - timedelta(days=2))
    ) == {closed_window}

    assert open_event in selectors.list_events_with_available_capacity()
    assert closed_window not in selectors.list_events_with_available_capacity()
    assert draft not in selectors.list_events_with_available_capacity()

    Registration.objects.create(
        user=user, event=open_event, status=Registration.Status.CONFIRMED
    )
    second_user = get_user_model().objects.create_user(
        "member2", "member2@example.com", "10000000002", "pw"
    )
    Registration.objects.create(
        user=second_user, event=open_event, status=Registration.Status.CONFIRMED
    )
    assert not selectors.list_events_with_available_capacity().exists()
