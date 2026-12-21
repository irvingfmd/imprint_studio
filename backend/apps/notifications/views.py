"""
Vistas para la app notifications.
"""

from django.conf import settings
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.responses import created_response, error_response, success_response

from .models import PushSubscription
from .serializers import PushSubscriptionSerializer, UnsubscribePushSerializer


class VapidPublicKeyView(APIView):
    """Llave pública VAPID para que el navegador arme la suscripción push."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success_response(
            data={"public_key": settings.VAPID_PUBLIC_KEY, "enabled": bool(settings.VAPID_PUBLIC_KEY)},
            message="VAPID public key retrieved",
        )


class PushSubscriptionView(APIView):
    """Registra o elimina la suscripción push del navegador actual."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PushSubscriptionSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        data = serializer.validated_data
        PushSubscription.objects.update_or_create(
            endpoint=data["endpoint"],
            defaults={
                "user": request.user,
                "p256dh_key": data["keys"]["p256dh"],
                "auth_key": data["keys"]["auth"],
            },
        )
        return created_response(data={}, message="Push subscription saved")

    def delete(self, request):
        serializer = UnsubscribePushSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        PushSubscription.objects.filter(
            endpoint=serializer.validated_data["endpoint"], user=request.user
        ).delete()
        return success_response(data={}, message="Push subscription removed")
