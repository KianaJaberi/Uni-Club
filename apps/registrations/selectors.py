from django.utils import timezone

from apps.accounts.models import User
from apps.events.models import Event
from common.db import exists, filter_optional, get_or_none

from .models import Registration

ACTIVE_STATUSES = (Registration.Status.PENDING, Registration.Status.CONFIRMED)


def get_registration(user, event):
    return get_or_none(Registration, user=user, event=event)


def get_registration_by_id(registration_id):
    return get_or_none(Registration, pk=registration_id)


def get_confirmed_registration(user, event):
    return get_or_none(
        Registration, user=user, event=event, status=Registration.Status.CONFIRMED
    )


def get_active_registration(user, event):
    return get_or_none(Registration, user=user, event=event, status__in=ACTIVE_STATUSES)


def list_event_registrations(event, status=None):
    queryset = Registration.objects.filter(event=event).select_related("user")
    return filter_optional(queryset, status=status)


def list_user_registrations(user, status=None, event=None):
    queryset = Registration.objects.filter(user=user).select_related("event")
    return filter_optional(queryset, status=status, event=event)


def list_registrations_by_status(status, event=None, user=None):
    queryset = Registration.objects.filter(status=status).select_related(
        "user", "event"
    )
    return filter_optional(queryset, event=event, user=user)


def list_confirmed_registrations(event):
    return list_event_registrations(event, status=Registration.Status.CONFIRMED)


def list_pending_registrations(event):
    return list_event_registrations(event, status=Registration.Status.PENDING)


def list_expired_pending_registrations(now=None):
    now = timezone.now() if now is None else now
    return Registration.objects.filter(
        status=Registration.Status.PENDING, expires_at__lte=now
    ).select_related("user", "event")


def list_confirmed_attendees(event):
    return User.objects.filter(
        registrations__event=event,
        registrations__status=Registration.Status.CONFIRMED,
    ).distinct()


def list_user_registered_events(user, status=None):
    statuses = (status,) if status is not None else (Registration.Status.CONFIRMED,)
    return Event.objects.filter(
        registrations__user=user, registrations__status__in=statuses
    ).distinct()


def count_registrations(event, status=None):
    return filter_optional(
        Registration.objects.filter(event=event), status=status
    ).count()


def count_confirmed_registrations(event):
    return count_registrations(event, status=Registration.Status.CONFIRMED)


def count_user_registrations(user, status=None):
    return filter_optional(
        Registration.objects.filter(user=user), status=status
    ).count()


def get_available_capacity(event):
    return max(event.capacity - count_confirmed_registrations(event), 0)


def is_event_full(event):
    return get_available_capacity(event) == 0


def has_active_registration(user, event):
    return exists(Registration, user=user, event=event, status__in=ACTIVE_STATUSES)


def has_confirmed_registration(user, event):
    return exists(
        Registration, user=user, event=event, status=Registration.Status.CONFIRMED
    )
