from django.contrib.auth.hashers import make_password
from django.core.exceptions import ValidationError
from django.db import transaction

from common.validation import (
    apply_fields,
    prepare_bulk_update,
    validate_field_names,
    validate_instance,
    validate_queryset,
    validate_update,
)

from . import selectors
from .models import User, VerificationCode


def _validate_user(user):
    validate_instance(user)
    if user.email and selectors.is_email_taken(user.email, exclude_pk=user.pk):
        raise ValidationError({"email": "A user with this email already exists."})
    return user


def create_user(**fields):
    validate_field_names(User, fields)
    password = fields.pop("password", None)
    if not password:
        raise ValidationError({"password": "This field cannot be blank."})
    user = apply_fields(User(), fields)
    user.set_password(password)
    _validate_user(user)
    user.save()
    return user


def update_user(user, **fields):
    validate_field_names(User, fields)
    if "password" in fields:
        if not fields["password"]:
            raise ValidationError({"password": "This field cannot be blank."})
        fields["password"] = make_password(fields["password"])
    validate_update(user, fields, extra_validator=_validate_user)
    user.save(update_fields=list(fields))
    return user


def delete_user(user):
    return user.delete()


def update_user_rows(queryset, **fields):
    if "password" in fields:
        raise ValidationError({"password": "Use update_user() to change passwords."})
    rows, cleaned_fields = prepare_bulk_update(queryset, User, fields)
    for row in rows:
        if row.email and selectors.is_email_taken(row.email, exclude_pk=row.pk):
            raise ValidationError({"email": "A user with this email already exists."})
    return queryset.update(**cleaned_fields)


def delete_user_rows(queryset):
    validate_queryset(queryset, User)
    return queryset.delete()


def create_verification_code(**fields):
    validate_field_names(VerificationCode, fields)
    verification_code = apply_fields(VerificationCode(), fields)
    validate_instance(verification_code)
    verification_code.save()
    return verification_code


def update_verification_code(verification_code, **fields):
    validate_field_names(VerificationCode, fields)
    validate_update(verification_code, fields)
    verification_code.save(update_fields=list(fields))
    return verification_code


def delete_verification_code(verification_code):
    return verification_code.delete()


def update_verification_code_rows(queryset, **fields):
    _, cleaned_fields = prepare_bulk_update(queryset, VerificationCode, fields)
    return queryset.update(**cleaned_fields)


def delete_verification_code_rows(queryset):
    validate_queryset(queryset, VerificationCode)
    return queryset.delete()


def mark_email_verified(user, verification_code):
    with transaction.atomic():
        update_verification_code(verification_code, is_used=True)
        update_user(user, is_email_verified=True)
    return user
