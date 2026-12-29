import pytest
from django.db import IntegrityError, transaction

from apps.associations import selectors
from apps.associations.models import Association

pytestmark = pytest.mark.django_db


def test_association_defaults_and_str(user):
    association = Association.objects.create(name="Chess Club", manager=user)
    assert str(association) == "Chess Club"
    assert association.description == ""
    assert association.logo.name is None
    assert association.is_active is True
    assert association.manager == user
    assert association.created_at is not None
    assert association.updated_at is not None


def test_association_name_unique(user):
    Association.objects.create(name="Chess Club", manager=user)
    with pytest.raises(IntegrityError), transaction.atomic():
        Association.objects.create(name="Chess Club", manager=user)


def test_association_manager_set_null_on_user_delete(user):
    association = Association.objects.create(name="Chess Club", manager=user)
    user.delete()
    association.refresh_from_db()
    assert association.manager is None


def test_association_selectors(user):
    association = Association.objects.create(name="Chess Club", manager=user)
    assert selectors.get_association_by_id(association.pk) == association
    assert selectors.get_association_by_name("Chess Club") == association
    assert selectors.get_association_by_id(-1) is None
    assert association in selectors.list_active_associations()

    association.is_active = False
    association.save()
    assert association not in selectors.list_active_associations()
