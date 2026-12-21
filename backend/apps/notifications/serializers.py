"""
Serializers para la app notifications.
"""

from rest_framework import serializers


class PushSubscriptionKeysSerializer(serializers.Serializer):
    p256dh = serializers.CharField(max_length=255)
    auth = serializers.CharField(max_length=255)


class PushSubscriptionSerializer(serializers.Serializer):
    """
    Mismo shape que PushSubscription.toJSON() en el navegador:
    {"endpoint": "...", "keys": {"p256dh": "...", "auth": "..."}}
    """

    endpoint = serializers.URLField(max_length=500)
    keys = PushSubscriptionKeysSerializer()


class UnsubscribePushSerializer(serializers.Serializer):
    endpoint = serializers.URLField(max_length=500)
