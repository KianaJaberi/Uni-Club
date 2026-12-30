from common.validation import (
    apply_fields,
    prepare_bulk_update,
    validate_field_names,
    validate_instance,
    validate_queryset,
    validate_update,
)

from .models import Event


def _validate_event(event):
    return validate_instance(event)


def create_event(**fields):
    validate_field_names(Event, fields)
    event = apply_fields(Event(), fields)
    _validate_event(event)
    event.save()
    return event


def update_event(event, **fields):
    validate_field_names(Event, fields)
    validate_update(event, fields, extra_validator=_validate_event)
    event.save(update_fields=list(fields))
    return event


def delete_event(event):
    return event.delete()


def update_event_rows(queryset, **fields):
    _, cleaned_fields = prepare_bulk_update(queryset, Event, fields)
    return queryset.update(**cleaned_fields)


def delete_event_rows(queryset):
    validate_queryset(queryset, Event)
    return queryset.delete()


def reschedule_event(event, *, start_datetime, end_datetime):
    return update_event(event, start_datetime=start_datetime, end_datetime=end_datetime)
