from common.db import get_or_none

from .models import Association


def get_association_by_id(association_id):
    return get_or_none(Association, pk=association_id)


def get_association_by_name(name):
    return get_or_none(Association, name=name)


def list_active_associations():
    return Association.objects.filter(is_active=True)
