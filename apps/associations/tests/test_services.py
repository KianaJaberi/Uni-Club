import pytest
from django.core.exceptions import ValidationError

from apps.accounts.models import User
from apps.associations import services
from apps.associations.models import Association

pytestmark = pytest.mark.django_db


def test_association_crud(user):
    association = services.create_association(
        name="Chess Club", description="Weekly meets", manager=user
    )
    assert Association.objects.filter(pk=association.pk).exists()
    assert association.is_active is True

    services.update_association(association, name="Chess Society", is_active=False)
    association.refresh_from_db()
    assert association.name == "Chess Society"
    assert association.is_active is False
    assert association.description == "Weekly meets"

    deleted, _ = services.delete_association(association)
    assert deleted == 1
    assert not Association.objects.filter(pk=association.pk).exists()


def test_association_bulk_writes():
    services.create_association(name="Club A")
    services.create_association(name="Club B", is_active=False)

    assert (
        services.update_association_rows(Association.objects.all(), is_active=False)
        == 2
    )
    assert not Association.objects.filter(is_active=True).exists()

    deleted, _ = services.delete_association_rows(Association.objects.all())
    assert deleted == 2
    assert not Association.objects.exists()


@pytest.mark.parametrize(
    "fields",
    [
        {"name": ""},
        {"name": "x" * 151},
        {"name": "Club", "unknown": 1},
        {"name": "Club", "created_at": "2026-01-01T00:00:00Z"},
    ],
)
def test_create_association_validates_fields(fields):
    with pytest.raises(ValidationError):
        services.create_association(**fields)
    assert not Association.objects.exists()


def test_create_and_update_association_validate_unique_name(user):
    services.create_association(name="Chess Club", manager=user)
    with pytest.raises(ValidationError):
        services.create_association(name="Chess Club")

    second = services.create_association(name="Debate Club")
    with pytest.raises(ValidationError):
        services.update_association(second, name="Chess Club")

    services.update_association(second, name="Debate Club")
    second.refresh_from_db()
    assert second.name == "Debate Club"


def test_association_bulk_update_validates_rows():
    services.create_association(name="Club A")
    services.create_association(name="Club B")
    with pytest.raises(ValidationError):
        services.update_association_rows(Association.objects.all(), name="")
    with pytest.raises(ValidationError):
        services.update_association_rows(Association.objects.all(), name="Same")
    assert set(Association.objects.values_list("name", flat=True)) == {
        "Club A",
        "Club B",
    }


def test_delete_association_rows_rejects_wrong_model(user):
    with pytest.raises(ValidationError):
        services.delete_association_rows(User.objects.all())
    assert User.objects.filter(pk=user.pk).exists()
