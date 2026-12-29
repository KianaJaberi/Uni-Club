from common.db import filter_optional, get_or_none

from .models import AssociationMember


def get_association_member(association, user):
    return get_or_none(AssociationMember, association=association, user=user)


def list_association_members(association, role=None):
    queryset = AssociationMember.objects.filter(association=association)
    return filter_optional(queryset, membership_role=role)


def list_user_memberships(user, active_only=True):
    queryset = AssociationMember.objects.filter(user=user)
    if active_only:
        queryset = queryset.filter(is_active=True)
    return queryset
