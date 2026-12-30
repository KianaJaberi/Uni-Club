from common.validation import (
    apply_fields,
    prepare_bulk_update,
    validate_field_names,
    validate_instance,
    validate_queryset,
    validate_update,
)

from .models import Association


def _validate_association(association):
    return validate_instance(association)


def create_association(**fields):
    validate_field_names(Association, fields)
    association = apply_fields(Association(), fields)
    _validate_association(association)
    association.save()
    return association


def update_association(association, **fields):
    validate_field_names(Association, fields)
    validate_update(association, fields, extra_validator=_validate_association)
    association.save(update_fields=list(fields))
    return association


def delete_association(association):
    return association.delete()


def update_association_rows(queryset, **fields):
    _, cleaned_fields = prepare_bulk_update(queryset, Association, fields)
    return queryset.update(**cleaned_fields)


def delete_association_rows(queryset):
    validate_queryset(queryset, Association)
    return queryset.delete()
