"""
Selectores para la app notifications.
"""

from django.db.models import QuerySet

from .models import PushSubscription


def get_subscriptions_for_user(user_id: str) -> QuerySet:
    return PushSubscription.objects.filter(user_id=user_id)
