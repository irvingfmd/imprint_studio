"""
Serializers para la app payments.
"""

from decimal import Decimal

from rest_framework import serializers

from core.media_access import build_file_download_url

from .models import Payment, PaymentMethod, PaymentType


class PaymentSerializer(serializers.ModelSerializer):
    """
    Representación completa de un pago.
    `proof_file_url` se sirve como enlace de descarga firmado y de corta
    duración cuando apunta a un comprobante local (ver core/media_access.py).
    Requiere `context={"request": request}` — si falta, retorna la ruta
    almacenada sin envolver (solo ocurre en tests que no pasan contexto).
    """

    proof_file_url = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            "id",
            "order",
            "amount",
            "payment_type",
            "payment_method",
            "payment_status",
            "proof_file_url",
            "manual_confirmation",
            "confirmed_by",
            "confirmed_at",
            "notes",
            "created_at",
        ]
        read_only_fields = fields

    def get_proof_file_url(self, obj: Payment) -> str:
        request = self.context.get("request")
        if request is None or not obj.proof_file_url:
            return obj.proof_file_url
        return build_file_download_url(obj.proof_file_url, request)


class OtherPendingPaymentSerializer(serializers.ModelSerializer):
    """
    Pago pendiente de otro pedido del mismo cliente — para la sugerencia de
    "transferencia combinada" al confirmar un pago manual (ver
    AdminOtherPendingPaymentsView). Solo lo mínimo para armar la sugerencia,
    nada de datos sensibles del pago.
    """

    order_id = serializers.UUIDField(source="order.id", read_only=True)
    order_title = serializers.CharField(source="order.title", read_only=True)

    class Meta:
        model = Payment
        fields = ["id", "order_id", "order_title", "amount"]
        read_only_fields = fields




class ManualConfirmationSerializer(serializers.Serializer):
    """Confirmación manual de pago por parte del administrador."""

    payment_type = serializers.ChoiceField(choices=PaymentType.choices)
    payment_method = serializers.ChoiceField(choices=PaymentMethod.choices)
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )
    notes = serializers.CharField(required=False, default="", allow_blank=True)


class ConfirmPaymentSerializer(serializers.Serializer):
    """Confirmación de un pago pendiente."""

    notes = serializers.CharField(required=False, default="", allow_blank=True)


class RejectPaymentSerializer(serializers.Serializer):
    """Rechazo de un pago pendiente."""

    reason = serializers.CharField()


class RefundSerializer(serializers.Serializer):
    """Registro de un reembolso."""

    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )
    reason = serializers.CharField()
