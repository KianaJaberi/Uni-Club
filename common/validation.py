from django.core.exceptions import ValidationError


def validate_field_names(model, fields):
    if not fields:
        raise ValidationError("At least one field must be provided.")
    allowed = {
        field.name
        for field in model._meta.concrete_fields
        if field is not model._meta.pk and field.editable
    }
    unknown = sorted(set(fields) - allowed)
    if unknown:
        raise ValidationError(
            f"Unknown or non-editable field(s) for {model.__name__}: "
            f"{', '.join(unknown)}"
        )


def apply_fields(instance, fields):
    for field, value in fields.items():
        setattr(instance, field, value)
    return instance


def validate_instance(instance, *, exclude=()):
    instance.full_clean(exclude=exclude)
    return instance


def validate_update(instance, fields, *, extra_validator=None):
    original = {field: getattr(instance, field) for field in fields}
    apply_fields(instance, fields)
    try:
        validate_instance(instance)
        if extra_validator is not None:
            extra_validator(instance)
    except Exception:
        for field, value in original.items():
            setattr(instance, field, value)
        raise
    return instance


def validate_queryset(queryset, model):
    if queryset.model is not model:
        raise ValidationError(f"Expected a {model.__name__} queryset.")


def unique_key_groups(model):
    groups = [
        (field.name,)
        for field in model._meta.concrete_fields
        if field.unique and field is not model._meta.pk
    ]
    groups.extend(tuple(keys) for keys in model._meta.unique_together)
    for constraint in model._meta.total_unique_constraints:
        if constraint.fields:
            keys = (
                (constraint.fields,)
                if isinstance(constraint.fields, str)
                else tuple(constraint.fields)
            )
            groups.append(keys)
    return groups


def validate_bulk_uniqueness(rows, fields):
    if not rows:
        return
    model = rows[0]._meta.model
    for keys in unique_key_groups(model):
        if not all(key in fields for key in keys):
            continue
        seen = set()
        for row in rows:
            values = tuple(getattr(row, key) for key in keys)
            if any(value is None for value in values):
                continue
            if values in seen:
                raise ValidationError(
                    f"Duplicate value for unique field(s): {', '.join(keys)}."
                )
            seen.add(values)


def prepare_bulk_update(queryset, model, fields):
    validate_queryset(queryset, model)
    validate_field_names(model, fields)
    rows = [apply_fields(row, fields) for row in queryset]
    for row in rows:
        validate_instance(row)
    validate_bulk_uniqueness(rows, fields)
    cleaned_fields = (
        {field: getattr(rows[0], field) for field in fields} if rows else fields
    )
    return rows, cleaned_fields
