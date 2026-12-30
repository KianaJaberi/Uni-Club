from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.association_member import selectors
from apps.association_member.models import AssociationMember

pytestmark = pytest.mark.django_db


def test_member_role_and_permission_queries(user, association):
    other_user = get_user_model().objects.create_user(
        "member2", "member2@example.com", "10000000002", "pw"
    )
    member = AssociationMember.objects.create(association=association, user=user)
    secretary = AssociationMember.objects.create(
        association=association,
        user=other_user,
        membership_role=AssociationMember.MembershipRole.SECRETARY,
        is_active=False,
    )

    assert selectors.get_active_association_member(association, user) == member
    assert selectors.get_active_association_member(association, other_user) is None
    assert (
        selectors.list_association_members(association, active_only=True).get()
        == member
    )
    assert selectors.list_active_association_members(association).get() == member
    assert not selectors.list_members_by_role(
        AssociationMember.MembershipRole.SECRETARY
    ).exists()
    assert (
        selectors.list_members_by_role(
            AssociationMember.MembershipRole.SECRETARY, active_only=False
        ).get()
        == secretary
    )
    assert not selectors.list_officers(association).exists()
    assert selectors.list_officers(association, active_only=False).get() == secretary
    assert selectors.list_users_in_association(association).get() == user
    assert selectors.count_active_members(association) == 1
    assert selectors.is_active_member(association, user)
    assert not selectors.is_active_member(association, other_user)
    assert selectors.has_membership_role(
        association, user, AssociationMember.MembershipRole.MEMBER
    )
    assert not selectors.is_officer(association, user)
    assert selectors.is_officer(association, other_user) is False
    assert selectors.is_association_manager(association, user) is True

    secretary.is_active = True
    secretary.save()
    assert selectors.is_officer(association, other_user)
    assert selectors.count_active_members(association) == 2
    assert set(selectors.list_users_in_association(association)) == {user, other_user}

    association.manager = None
    association.save()
    assert not selectors.is_association_manager(association, user)


def test_ended_memberships_query(user, association):
    now = timezone.now()
    member = AssociationMember.objects.create(association=association, user=user)
    AssociationMember.objects.filter(pk=member.pk).update(
        join_date=now - timedelta(days=2), end_date=now - timedelta(days=1)
    )

    assert selectors.list_ended_memberships(now=now).get() == member
    assert (
        selectors.list_ended_memberships(association, now=now + timedelta(days=1)).get()
        == member
    )
    assert not selectors.list_ended_memberships(
        association, now=now - timedelta(days=2)
    ).exists()
