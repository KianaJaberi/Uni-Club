from django.db.models import Count, Q

from apps.accounts.models import User
from apps.association_member.models import AssociationMember
from apps.associations.models import Association
from apps.events.models import Event
from apps.registrations.models import Registration
from common.db import filter_optional


def count_registrations_by_status(event=None, association=None):
    queryset = Registration.objects.all()
    if event is not None:
        queryset = queryset.filter(event=event)
    if association is not None:
        queryset = queryset.filter(event__association=association)
    counts = {status.value: 0 for status in Registration.Status}
    counts.update(queryset.values_list("status").annotate(count=Count("id")))
    return counts


def get_event_registration_summary(event):
    counts = count_registrations_by_status(event=event)
    counts["capacity"] = event.capacity
    counts["available"] = max(event.capacity - counts[Registration.Status.CONFIRMED], 0)
    return counts


def list_event_registration_stats(association=None, status=None):
    queryset = Event.objects.all()
    if association is not None:
        queryset = queryset.filter(association=association)
    queryset = filter_optional(queryset, status=status)
    return queryset.annotate(
        total_registrations=Count("registrations"),
        confirmed_registrations=Count(
            "registrations",
            filter=Q(registrations__status=Registration.Status.CONFIRMED),
        ),
        pending_registrations=Count(
            "registrations",
            filter=Q(registrations__status=Registration.Status.PENDING),
        ),
    ).select_related("association")


def get_association_membership_summary(association):
    counts = {role.value: 0 for role in AssociationMember.MembershipRole}
    counts.update(
        AssociationMember.objects.filter(association=association, is_active=True)
        .values_list("membership_role")
        .annotate(count=Count("id"))
    )
    counts["total_active"] = sum(
        counts[role.value] for role in AssociationMember.MembershipRole
    )
    return counts


def get_user_activity_summary(user):
    return {
        "active_memberships": AssociationMember.objects.filter(
            user=user, is_active=True
        ).count(),
        "confirmed_registrations": Registration.objects.filter(
            user=user, status=Registration.Status.CONFIRMED
        ).count(),
        "created_events": Event.objects.filter(created_by=user).count(),
        "managed_associations": Association.objects.filter(manager=user).count(),
    }


def count_active_users():
    return User.objects.filter(is_active=True).count()
