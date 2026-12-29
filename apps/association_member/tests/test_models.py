from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction

from apps.accounts.models import User
from apps.association_member import selectors
from apps.association_member.models import AssociationMember
from apps.associations.models import Association

pytestmark = pytest.mark.django_db


def test_member_defaults_and_roles(user, association):
    member = AssociationMember.objects.create(association=association, user=user)
    assert member.membership_role == AssociationMember.MembershipRole.MEMBER
    assert member.is_active is True
    assert member.join_date is not None
    assert member.end_date is None
    assert str(member) == (
        f"{user} in {association} ({AssociationMember.MembershipRole.MEMBER})"
    )

    member.membership_role = AssociationMember.MembershipRole.SECRETARY
    member.save()
    assert str(member) == (
        f"{user} in {association} ({AssociationMember.MembershipRole.SECRETARY})"
    )

    assert AssociationMember.MembershipRole.VICE_SECRETARY == "VICE_SECRETARY"


def test_unique_membership_per_association_and_user(user, association):
    AssociationMember.objects.create(association=association, user=user)
    with pytest.raises(IntegrityError), transaction.atomic():
        AssociationMember.objects.create(association=association, user=user)


def test_same_user_can_join_multiple_associations(user):
    first = Association.objects.create(name="First Club")
    second = Association.objects.create(name="Second Club")
    AssociationMember.objects.create(association=first, user=user)
    AssociationMember.objects.create(association=second, user=user)
    assert AssociationMember.objects.filter(user=user).count() == 2


def test_member_end_date_check_constraint(user, association):
    member = AssociationMember.objects.create(association=association, user=user)
    with pytest.raises(IntegrityError), transaction.atomic():
        AssociationMember.objects.filter(pk=member.pk).update(
            end_date=member.join_date - timedelta(days=1)
        )


def test_member_cascade_on_association_delete(user, association):
    AssociationMember.objects.create(association=association, user=user)
    association.delete()
    assert not AssociationMember.objects.exists()


def test_member_cascade_on_user_delete(user, association):
    AssociationMember.objects.create(association=association, user=user)
    user.delete()
    assert not AssociationMember.objects.exists()


def test_member_selectors(user, association):
    member = AssociationMember.objects.create(association=association, user=user)
    assert selectors.get_association_member(association, user) == member
    assert selectors.get_association_member(association, None) is None
    assert member in selectors.list_association_members(association)

    member.membership_role = AssociationMember.MembershipRole.SECRETARY
    member.save()
    assert member in selectors.list_association_members(
        association, AssociationMember.MembershipRole.SECRETARY
    )
    assert not selectors.list_association_members(
        association, AssociationMember.MembershipRole.VICE_SECRETARY
    ).exists()
    assert member in selectors.list_user_memberships(user)

    member.is_active = False
    member.save()
    assert member not in selectors.list_user_memberships(user)
    assert member in selectors.list_user_memberships(user, active_only=False)


def test_member_related_names(user, association):
    member = AssociationMember.objects.create(association=association, user=user)
    assert member in association.members.all()
    assert member in user.association_memberships.all()
    assert isinstance(user, User)
