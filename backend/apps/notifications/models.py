"""
Modelos de la app notifications.

PushSubscription: suscripción de un navegador/dispositivo a notificaciones
push (Web Push API) para un usuario — un usuario puede tener varias (una
por navegador/dispositivo donde aceptó notificaciones).
"""

import uuid

from django.db import models

from apps.authentication.models import User


class PushSubscription(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="push_subscriptions")

    # Datos que entrega pushManager.subscribe() en el navegador — endpoint
    # es único por navegador/dispositivo, las llaves son necesarias para
    # cifrar el payload (ver WebPushService).
    endpoint = models.URLField(max_length=500, unique=True)
    p256dh_key = models.CharField(max_length=255)
    auth_key = models.CharField(max_length=255)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "push_subscriptions"
        indexes = [models.Index(fields=["user"])]

    def __str__(self) -> str:
        return f"Push subscription — {self.user_id} ({self.endpoint[:40]}...)"
