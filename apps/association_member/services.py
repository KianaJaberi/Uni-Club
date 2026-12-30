from django.core.exceptions import ValidationError
from django.utils import timezone

from common.validation import (
    apply_fields,
    prepare_bulk_update,
    validate_field_names,
    validate_instance,
    validate_queryset,
    validate_update,
)

from .models import AssociationMember


def _validate_association_member(member):
    validate_instance(member)
    if (
        member.pk is None
        and member.end_date is not None
        and member.end_date < timezone.now()
    ):
        raise ValidationError(
            {"end_date": "End date cannot be earlier than the join date."}
        )
    return member


def create_association_member(**fields):
    validate_field_names(AssociationMember, fields)
    member = apply_fields(AssociationMember(), fields)
    _validate_association_member(member)
    member.save()
    return member


def update_association_member(association_member, **fields):
    validate_field_names(AssociationMember, fields)
    validate_update(
        association_member, fields, extra_validator=_validate_association_member
    )
    association_member.save(update_fields=list(fields))
    return association_member


def delete_association_member(association_member):
    return association_member.delete()


def update_association_member_rows(queryset, **fields):
    _, cleaned_fields = prepare_bulk_update(queryset, AssociationMember, fields)
    return queryset.update(**cleaned_fields)


def delete_association_member_rows(queryset):
    validate_queryset(queryset, AssociationMember)
    return queryset.delete()


def end_membership(association_member, *, end_date=None):
    end_date = timezone.now() if end_date is None else end_date
    return update_association_member(
        association_member, is_active=False, end_date=end_date
    )
