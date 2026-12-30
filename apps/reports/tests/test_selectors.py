import pytest

from apps.accounts.models import User
from apps.association_member.models import AssociationMember
from apps.events.models import Event
from apps.registrations import selectors as registration_selectors
from apps.registrations.models import Registration
from apps.reports import selectors

pytestmark = pytest.mark.django_db


def test_registration_and_event_reporting_queries(
    user, association, event, registration
):
    other_user = User.objects.create_user(
        "member2", "member2@example.com", "10000000002", "pw"
    )
    Registration.objects.create(
        user=other_user, event=event, status=Registration.Status.CONFIRMED
    )
    registration.status = Registration.Status.CANCELLED
    registration.save()

    counts = selectors.count_registrations_by_status(event=event)
    assert counts == {
        "PENDING": 0,
        "CONFIRMED": 1,
        "CANCELLED": 1,
        "EXPIRED": 0,
    }
    assert selectors.count_registrations_by_status(association=association) == counts

    summary = selectors.get_event_registration_summary(event)
    assert summary == {
        "PENDING": 0,
        "CONFIRMED": 1,
        "CANCELLED": 1,
        "EXPIRED": 0,
        "capacity": 10,
        "available": 9,
    }

    stats = selectors.list_event_registration_stats(association=association).get()
    assert stats.total_registrations == 2
    assert stats.confirmed_registrations == 1
    assert stats.pending_registrations == 0

    Event.objects.filter(pk=event.pk).update(status=Event.Status.CANCELLED)
    assert not selectors.list_event_registration_stats(
        status=Event.Status.PUBLISHED
    ).exists()
    assert registration in registration_selectors.list_registrations_by_status(
        Registration.Status.CANCELLED
    )


def test_membership_and_user_activity_reporting_queries(user, association, event):
    AssociationMember.objects.create(
        association=association,
        user=user,
        membership_role=AssociationMember.MembershipRole.SECRETARY,
    )
    Registration.objects.create(
        user=user, event=event, status=Registration.Status.CONFIRMED
    )

    membership = selectors.get_association_membership_summary(association)
    assert membership == {
        "SECRETARY": 1,
        "VICE_SECRETARY": 0,
        "MEMBER": 0,
        "total_active": 1,
    }

    assert selectors.get_user_activity_summary(user) == {
        "active_memberships": 1,
        "confirmed_registrations": 1,
        "created_events": 1,
        "managed_associations": 1,
    }
    assert selectors.count_active_users() == 1
