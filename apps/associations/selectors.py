from django.db.models import Q

from common.db import filter_optional, get_or_none

from .models import Association


def get_association_by_id(association_id):
    return get_or_none(Association, pk=association_id)


def get_association_by_name(name):
    return get_or_none(Association, name=name)


def association_exists(name, *, exclude_pk=None):
    queryset = Association.objects.filter(name=name)
    if exclude_pk is not None:
        queryset = queryset.exclude(pk=exclude_pk)
    return queryset.exists()


def list_active_associations():
    return Association.objects.filter(is_active=True)


def list_inactive_associations():
    return Association.objects.filter(is_active=False)


def list_associations_by_manager(manager, active_only=None):
    queryset = Association.objects.filter(manager=manager).select_related("manager")
    return filter_optional(queryset, is_active=active_only)


def list_managed_associations(manager, active_only=True):
    queryset = Association.objects.filter(manager=manager)
    if active_only:
        queryset = queryset.filter(is_active=True)
    return queryset.select_related("manager")


def list_associations_for_user(user, active_only=True):
    queryset = Association.objects.filter(members__user=user, members__is_active=True)
    if active_only:
        queryset = queryset.filter(is_active=True)
    return queryset.distinct()


def search_associations(query, active_only=None):
    if not query:
        return Association.objects.none()
    queryset = Association.objects.filter(
        Q(name__icontains=query) | Q(description__icontains=query)
    )
    return filter_optional(queryset, is_active=active_only)


def count_active_associations():
    return list_active_associations().count()
