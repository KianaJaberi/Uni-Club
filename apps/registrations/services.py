from django.db import transaction
from django.utils import timezone

from common.validation import (
    apply_fields,
    prepare_bulk_update,
    validate_field_names,
    validate_instance,
    validate_queryset,
    validate_update,
)

from . import selectors
from .models import Registration


def _validate_registration(registration):
    return validate_instance(registration)


def create_registration(**fields):
    validate_field_names(Registration, fields)
    registration = apply_fields(Registration(), fields)
    _validate_registration(registration)
    registration.save()
    return registration


def update_registration(registration, **fields):
    validate_field_names(Registration, fields)
    validate_update(registration, fields, extra_validator=_validate_registration)
    registration.save(update_fields=list(fields))
    return registration


def delete_registration(registration):
    return registration.delete()


def update_registration_rows(queryset, **fields):
    _, cleaned_fields = prepare_bulk_update(queryset, Registration, fields)
    return queryset.update(**cleaned_fields)


def delete_registration_rows(queryset):
    validate_queryset(queryset, Registration)
    return queryset.delete()


def register_for_event(user, event):
    return create_registration(user=user, event=event)


def confirm_registration(registration):
    return update_registration(
        registration,
        status=Registration.Status.CONFIRMED,
        registered_at=timezone.now(),
    )


def cancel_registration(registration):
    return update_registration(
        registration,
        status=Registration.Status.CANCELLED,
        cancelled_at=timezone.now(),
    )


def expire_pending_registrations(now=None):
    with transaction.atomic():
        return update_registration_rows(
            selectors.list_expired_pending_registrations(now=now),
            status=Registration.Status.EXPIRED,
        )
