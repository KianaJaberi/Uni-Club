from common.db import filter_optional, get_or_none

from .models import Registration


def get_registration(user, event):
    return get_or_none(Registration, user=user, event=event)


def list_event_registrations(event, status=None):
    queryset = Registration.objects.filter(event=event)
    return filter_optional(queryset, status=status)


def list_user_registrations(user):
    return Registration.objects.filter(user=user)
