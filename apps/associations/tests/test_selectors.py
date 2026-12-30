import pytest

from apps.association_member.models import AssociationMember
from apps.associations import selectors
from apps.associations.models import Association

pytestmark = pytest.mark.django_db


def test_association_exists_and_status_queries(user, association):
    assert selectors.association_exists(association.name)
    assert not selectors.association_exists(association.name, exclude_pk=association.pk)
    assert not selectors.association_exists("Missing Club")

    assert association in selectors.list_active_associations()
    assert not selectors.list_inactive_associations().exists()
    assert selectors.count_active_associations() == 1

    association.is_active = False
    association.save()
    assert not selectors.list_active_associations().exists()
    assert association in selectors.list_inactive_associations()
    assert selectors.count_active_associations() == 0


def test_association_manager_search_and_member_queries(user, association):
    other = Association.objects.create(name="Robotics Club", manager=user)
    inactive = Association.objects.create(
        name="Closed Club", manager=user, is_active=False
    )
    AssociationMember.objects.create(association=association, user=user)

    assert set(selectors.list_associations_by_manager(user)) == {
        association,
        other,
        inactive,
    }
    assert set(selectors.list_associations_by_manager(user, active_only=True)) == {
        association,
        other,
    }
    assert set(selectors.list_managed_associations(user)) == {association, other}
    assert set(selectors.search_associations("club")) == {other, inactive}
    assert set(selectors.search_associations("test")) == {association}
    assert set(selectors.search_associations("robotics", active_only=True)) == {other}
    assert not selectors.search_associations("").exists()
    assert selectors.list_associations_for_user(user).get() == association

    association.is_active = False
    association.save()
    assert not selectors.list_associations_for_user(user).exists()
    assert (
        selectors.list_associations_for_user(user, active_only=False).get()
        == association
    )
