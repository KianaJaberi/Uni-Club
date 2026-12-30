from django.db.models import Count, F, Q
from django.utils import timezone

from apps.registrations.models import Registration
from common.db import exists, filter_optional, get_or_none

from .models import Event


def get_event_by_id(event_id):
    return get_or_none(Event, pk=event_id)


def list_events_by_association(association, status=None):
    queryset = Event.objects.filter(association=association).select_related(
        "association"
    )
    return filter_optional(queryset, status=status)


def list_events_by_status(status, association=None):
    queryset = Event.objects.filter(status=status).select_related("association")
    return filter_optional(queryset, association=association)


def list_events_by_creator(user, status=None):
    queryset = Event.objects.filter(created_by=user).select_related("association")
    return filter_optional(queryset, status=status)


def list_published_events():
    return Event.objects.filter(status=Event.Status.PUBLISHED).select_related(
        "association"
    )


def list_upcoming_events(now=None):
    now = timezone.now() if now is None else now
    return list_published_events().filter(start_datetime__gte=now)


def list_past_events(now=None, status=None):
    now = timezone.now() if now is None else now
    queryset = Event.objects.filter(end_datetime__lt=now).select_related("association")
    return filter_optional(queryset, status=status)


def list_events_in_range(start, end, association=None, status=None):
    queryset = Event.objects.filter(start_datetime__lt=end, end_datetime__gt=start)
    return filter_optional(
        queryset, association=association, status=status
    ).select_related("association")


def list_open_registration_events(now=None, association=None):
    now = timezone.now() if now is None else now
    queryset = (
        list_published_events()
        .filter(
            start_datetime__gte=now,
        )
        .filter(
            Q(registration_start__isnull=True) | Q(registration_start__lte=now),
            Q(registration_end__isnull=True) | Q(registration_end__gte=now),
        )
    )
    return filter_optional(queryset, association=association)


def list_events_with_available_capacity(now=None, association=None):
    return (
        list_open_registration_events(now=now, association=association)
        .annotate(
            confirmed_registrations=Count(
                "registrations",
                filter=Q(registrations__status=Registration.Status.CONFIRMED),
            )
        )
        .filter(confirmed_registrations__lt=F("capacity"))
    )


def search_events(query, status=None, association=None):
    if not query:
        return Event.objects.none()
    queryset = Event.objects.filter(
        Q(title__icontains=query)
        | Q(description__icontains=query)
        | Q(location__icontains=query)
    )
    return filter_optional(
        queryset, status=status, association=association
    ).select_related("association")


def count_events(association=None, status=None):
    return filter_optional(
        Event.objects.all(), association=association, status=status
    ).count()


def event_exists(event_id):
    return exists(Event, pk=event_id)
