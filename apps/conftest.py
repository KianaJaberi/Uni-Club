from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.associations.models import Association
from apps.events.models import Event
from apps.registrations.models import Registration


@pytest.fixture
def user(db):
    return get_user_model().objects.create_user(
        "testuser", "test@example.com", "10000000001", "TestPass123!"
    )


@pytest.fixture
def association(user):
    return Association.objects.create(name="Test Association", manager=user)


@pytest.fixture
def event(association, user):
    now = timezone.now()
    return Event.objects.create(
        association=association,
        title="Test Event",
        location="Main Hall",
        start_datetime=now + timedelta(days=1),
        end_datetime=now + timedelta(days=2),
        capacity=10,
        created_by=user,
    )


@pytest.fixture
def registration(user, event):
    return Registration.objects.create(user=user, event=event)
