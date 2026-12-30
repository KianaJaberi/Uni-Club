from django.utils import timezone

from apps.accounts.models import User
from apps.associations.models import Association
from common.db import exists, filter_optional, get_or_none

from .models import AssociationMember

ACTIVE_ROLES = (
    AssociationMember.MembershipRole.SECRETARY,
    AssociationMember.MembershipRole.VICE_SECRETARY,
)


def get_association_member(association, user):
    return get_or_none(AssociationMember, association=association, user=user)


def get_active_association_member(association, user):
    return get_or_none(
        AssociationMember, association=association, user=user, is_active=True
    )


def list_association_members(association, role=None, active_only=None):
    queryset = AssociationMember.objects.filter(association=association)
    return filter_optional(queryset, membership_role=role, is_active=active_only)


def list_active_association_members(association, role=None):
    return list_association_members(
        association, role=role, active_only=True
    ).select_related("user")


def list_user_memberships(user, active_only=True):
    queryset = AssociationMember.objects.filter(user=user).select_related("association")
    if active_only:
        queryset = queryset.filter(is_active=True)
    return queryset


def list_members_by_role(role, association=None, active_only=True):
    queryset = AssociationMember.objects.filter(membership_role=role)
    if active_only:
        queryset = queryset.filter(is_active=True)
    return filter_optional(queryset, association=association).select_related(
        "user", "association"
    )


def list_officers(association, active_only=True):
    queryset = AssociationMember.objects.filter(
        association=association, membership_role__in=ACTIVE_ROLES
    )
    if active_only:
        queryset = queryset.filter(is_active=True)
    return queryset.select_related("user")


def list_users_in_association(association, role=None):
    queryset = User.objects.filter(
        association_memberships__association=association,
        association_memberships__is_active=True,
    )
    return filter_optional(
        queryset, association_memberships__membership_role=role
    ).distinct()


def list_ended_memberships(association=None, now=None):
    now = timezone.now() if now is None else now
    queryset = AssociationMember.objects.filter(end_date__lte=now)
    return filter_optional(queryset, association=association).select_related(
        "user", "association"
    )


def count_active_members(association, role=None):
    return list_active_association_members(association, role=role).count()


def is_active_member(association, user):
    return exists(AssociationMember, association=association, user=user, is_active=True)


def has_membership_role(association, user, role):
    return exists(
        AssociationMember,
        association=association,
        user=user,
        membership_role=role,
        is_active=True,
    )


def is_officer(association, user):
    return exists(
        AssociationMember,
        association=association,
        user=user,
        membership_role__in=ACTIVE_ROLES,
        is_active=True,
    )


def is_association_manager(association, user):
    return exists(Association, pk=association.pk, manager=user)
