from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts.models import User
from apps.association_member import services
from apps.association_member.models import AssociationMember
from apps.associations.models import Association

pytestmark = pytest.mark.django_db


def test_association_member_crud(user, association):
    member = services.create_association_member(association=association, user=user)
    assert AssociationMember.objects.filter(pk=member.pk).exists()
    assert member.membership_role == AssociationMember.MembershipRole.MEMBER

    services.update_association_member(
        member,
        membership_role=AssociationMember.MembershipRole.SECRETARY,
        is_active=False,
    )
    member.refresh_from_db()
    assert member.membership_role == AssociationMember.MembershipRole.SECRETARY
    assert member.is_active is False

    deleted, _ = services.delete_association_member(member)
    assert deleted == 1
    assert not AssociationMember.objects.filter(pk=member.pk).exists()


def test_association_member_bulk_writes(user, association):
    other_association = Association.objects.create(name="Second Club")
    services.create_association_member(association=association, user=user)
    services.create_association_member(association=other_association, user=user)

    assert (
        services.update_association_member_rows(
            AssociationMember.objects.all(), is_active=False
        )
        == 2
    )
    assert not AssociationMember.objects.filter(is_active=True).exists()

    deleted, _ = services.delete_association_member_rows(
        AssociationMember.objects.filter(is_active=False)
    )
    assert deleted == 2
    assert not AssociationMember.objects.exists()


@pytest.mark.parametrize(
    "fields",
    [
        {"membership_role": "INVALID"},
        {"end_date": timezone.now() - timedelta(days=1)},
        {"join_date": timezone.now()},
        {"unknown": 1},
    ],
)
def test_create_association_member_validates_fields(user, association, fields):
    with pytest.raises(ValidationError):
        services.create_association_member(association=association, user=user, **fields)
    assert not AssociationMember.objects.exists()


def test_create_association_member_rejects_missing_relations():
    with pytest.raises(ValidationError):
        services.create_association_member()


def test_create_association_member_rejects_duplicate_membership(user, association):
    services.create_association_member(association=association, user=user)
    with pytest.raises(ValidationError):
        services.create_association_member(association=association, user=user)
    assert AssociationMember.objects.count() == 1


def test_update_association_member_validates_end_date(user, association):
    member = services.create_association_member(association=association, user=user)
    with pytest.raises(ValidationError):
        services.update_association_member(
            member, end_date=member.join_date - timedelta(seconds=1)
        )
    with pytest.raises(ValidationError):
        services.update_association_member(member, membership_role="INVALID")
    member.refresh_from_db()
    assert member.end_date is None


def test_association_member_bulk_update_validates_rows(user, association):
    services.create_association_member(association=association, user=user)
    with pytest.raises(ValidationError):
        services.update_association_member_rows(
            AssociationMember.objects.all(), membership_role="INVALID"
        )
    assert (
        AssociationMember.objects.get().membership_role
        == AssociationMember.MembershipRole.MEMBER
    )


def test_delete_association_member_rows_rejects_wrong_model(user):
    with pytest.raises(ValidationError):
        services.delete_association_member_rows(User.objects.all())
    assert User.objects.filter(pk=user.pk).exists()


def test_end_membership(user, association):
    member = services.create_association_member(association=association, user=user)
    services.end_membership(member)
    member.refresh_from_db()
    assert member.is_active is False
    assert member.end_date is not None
    assert member.end_date >= member.join_date
