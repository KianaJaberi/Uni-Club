from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts.models import User
from apps.events import services
from apps.events.models import Event

pytestmark = pytest.mark.django_db


def test_event_crud(association, user):
    now = timezone.now()
    event = services.create_event(
        association=association,
        title="Robotics Workshop",
        location="Lab 1",
        start_datetime=now + timedelta(days=1),
        end_datetime=now + timedelta(days=2),
        capacity=20,
        created_by=user,
    )
    assert Event.objects.filter(pk=event.pk).exists()
    assert event.status == Event.Status.DRAFT

    services.update_event(
        event, title="Advanced Robotics", status=Event.Status.PUBLISHED, capacity=30
    )
    event.refresh_from_db()
    assert event.title == "Advanced Robotics"
    assert event.status == Event.Status.PUBLISHED
    assert event.capacity == 30
    assert event.location == "Lab 1"

    deleted, _ = services.delete_event(event)
    assert deleted == 1
    assert not Event.objects.filter(pk=event.pk).exists()


def test_event_bulk_writes(event, association, user):
    now = timezone.now()
    services.create_event(
        association=association,
        title="Second Event",
        location="Hall",
        start_datetime=now + timedelta(days=3),
        end_datetime=now + timedelta(days=4),
        capacity=10,
        created_by=user,
    )

    assert (
        services.update_event_rows(Event.objects.all(), status=Event.Status.CANCELLED)
        == 2
    )
    assert not Event.objects.filter(status=Event.Status.DRAFT).exists()

    deleted, _ = services.delete_event_rows(Event.objects.all())
    assert deleted == 2
    assert not Event.objects.exists()


@pytest.mark.parametrize(
    "overrides",
    [
        {"title": ""},
        {"location": ""},
        {"capacity": 0},
        {"capacity": -5},
        {"status": "INVALID"},
        {"end_datetime": "not-a-datetime"},
        {"start_datetime": None},
        {"unknown": 1},
        {"created_at": "2026-01-01T00:00:00Z"},
    ],
)
def test_create_event_validates_fields(association, user, overrides):
    now = timezone.now()
    fields = {
        "association": association,
        "title": "Workshop",
        "location": "Hall",
        "start_datetime": now + timedelta(days=1),
        "end_datetime": now + timedelta(days=2),
        "capacity": 10,
        "created_by": user,
    }
    fields.update(overrides)
    with pytest.raises(ValidationError):
        services.create_event(**fields)
    assert not Event.objects.exists()


@pytest.mark.parametrize(
    "overrides",
    [
        {"end_datetime": "not-a-datetime"},
        {"start_datetime": None},
        {"capacity": 0},
        {"end_datetime": timedelta(days=0)},
        {
            "registration_start": timedelta(days=2),
            "registration_end": timedelta(days=1),
        },
    ],
)
def test_create_event_validates_datetime_order(association, user, overrides):
    now = timezone.now()
    fields = {
        "association": association,
        "title": "Workshop",
        "location": "Hall",
        "start_datetime": now + timedelta(days=1),
        "end_datetime": now + timedelta(days=2),
        "capacity": 10,
        "created_by": user,
    }
    for key, value in overrides.items():
        fields[key] = now + value if isinstance(value, timedelta) else value
    with pytest.raises(ValidationError):
        services.create_event(**fields)


def test_update_event_validates_state(event):
    with pytest.raises(ValidationError):
        services.update_event(event, capacity=0)
    with pytest.raises(ValidationError):
        services.update_event(event, status="INVALID")
    with pytest.raises(ValidationError):
        services.update_event(
            event, end_datetime=event.start_datetime - timedelta(hours=1)
        )
    with pytest.raises(ValidationError):
        services.update_event(
            event,
            registration_start=event.start_datetime + timedelta(hours=1),
            registration_end=event.start_datetime,
        )
    event.refresh_from_db()
    assert event.capacity == 10
    assert event.status == Event.Status.DRAFT


def test_event_bulk_update_validates_rows(event):
    with pytest.raises(ValidationError):
        services.update_event_rows(Event.objects.all(), capacity=0)
    with pytest.raises(ValidationError):
        services.update_event_rows(Event.objects.all(), status="INVALID")
    assert Event.objects.get().capacity == 10


def test_delete_event_rows_rejects_wrong_model(user):
    with pytest.raises(ValidationError):
        services.delete_event_rows(User.objects.all())
    assert User.objects.filter(pk=user.pk).exists()


def test_reschedule_event(event):
    now = timezone.now()
    new_start = now + timedelta(days=5)
    new_end = now + timedelta(days=6)
    services.reschedule_event(event, start_datetime=new_start, end_datetime=new_end)
    event.refresh_from_db()
    assert event.start_datetime == new_start
    assert event.end_datetime == new_end

    with pytest.raises(ValidationError):
        services.reschedule_event(event, start_datetime=new_end, end_datetime=new_start)
    event.refresh_from_db()
    assert event.start_datetime == new_start
