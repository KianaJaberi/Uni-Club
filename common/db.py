def get_or_none(model, **filters):
    return model.objects.filter(**filters).first()


def filter_optional(queryset, **filters):
    return queryset.filter(
        **{field: value for field, value in filters.items() if value is not None}
    )


def exists(model, **filters):
    return filter_optional(model.objects.all(), **filters).exists()
