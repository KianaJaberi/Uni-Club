from django.utils import timezone

from common.db import filter_optional, get_or_none

from .models import Event


def get_event_by_id(event_id):
    return get_or_none(Event, pk=event_id)


def list_events_by_association(association, status=None):
    queryset = Event.objects.filter(association=association)
    return filter_optional(queryset, status=status)


def list_published_events():
    return Event.objects.filter(status=Event.Status.PUBLISHED)


def list_upcoming_events():
    return Event.objects.filter(
        status=Event.Status.PUBLISHED,
        start_datetime__gte=timezone.now(),
    )
