"""
Serializers para la app orders.
"""

from django.core.exceptions import ObjectDoesNotExist
from rest_framework import serializers

from core.media_access import build_file_download_url
from core.phone import normalize_mx_phone

from .models import DeliveryMethod, FileType, InternalNote, Order, OrderPriority, RequestFile, RequestType




class OrderDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = [
            "id",
            "title",
            "description",
            "color",
            "quantity",
            "dimensions_notes",
            "request_type",
            "priority",
            "status",
            "payment_status",
            "delivery_method",
            "estimated_delivery_date",
            "approved_at",
            "ready_at",
            "delivered_at",
            "cancelled_at",
            "cancellation_reason",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "payment_status",
            "approved_at",
            "ready_at",
            "delivered_at",
            "cancelled_at",
            "created_at",
            "updated_at",
        ]


class AdminOrderDetailSerializer(OrderDetailSerializer):
    """Serializer de detalle para admins. Incluye envío anidado y cotización activa."""

    shipment = serializers.SerializerMethodField()
    active_quote = serializers.SerializerMethodField()
    # Para el botón "Enviar por WhatsApp" del detalle de pedido.
    customer_first_name = serializers.CharField(source="customer.first_name", read_only=True)
    customer_last_name = serializers.CharField(source="customer.last_name", read_only=True)
    customer_phone = serializers.CharField(source="customer.phone", read_only=True)

    class Meta(OrderDetailSerializer.Meta):
        fields = OrderDetailSerializer.Meta.fields + [
            "shipment",
            "active_quote",
            "customer_first_name",
            "customer_last_name",
            "customer_phone",
        ]

    def get_active_quote(self, obj) -> dict | None:
        from apps.quotes.models import Quote
        from apps.quotes.serializers import QuoteSerializer

        quotes = Quote.objects.filter(order=obj, is_deleted=False)
        quote = quotes.order_by("-created_at").first()
        if not quote:
            return None
        data = QuoteSerializer(quote).data
        # Número de cotización del pedido (1 = la primera); el nombre del PDF agrega _V2, _V3…
        data["version"] = quotes.count()
        return data

    def get_shipment(self, obj) -> dict | None:
        try:
            s = obj.shipment
            return {
                "id": str(s.id),
                "carrier_name": s.carrier_name,
                "tracking_number": s.tracking_number,
                "shipping_cost": str(s.shipping_cost),
                "shipped_at": s.shipped_at.isoformat() if s.shipped_at else None,
                "delivered_at": s.delivered_at.isoformat() if s.delivered_at else None,
                "shipping_notes": s.shipping_notes,
            }
        except ObjectDoesNotExist:
            return None




class RequestFileSerializer(serializers.ModelSerializer):
    """
    `file_url` se sirve como un enlace de descarga firmado y de corta
    duración cuando apunta a un archivo local (ver core/media_access.py).
    Requiere `context={"request": request}` — si falta, retorna la ruta
    almacenada sin envolver (solo ocurre en tests que no pasan contexto).
    """

    file_url = serializers.SerializerMethodField()

    class Meta:
        model = RequestFile
        fields = [
            "id",
            "file_type",
            "file_url",
            "original_filename",
            "mime_type",
            "file_size_bytes",
            "uploaded_at",
        ]

    def get_file_url(self, obj: RequestFile) -> str:
        request = self.context.get("request")
        if request is None:
            return obj.file_url
        return build_file_download_url(obj.file_url, request)


class RequestFileUploadSerializer(serializers.Serializer):
    file_url = serializers.URLField(max_length=2048)
    file_type = serializers.ChoiceField(choices=FileType.choices)
    original_filename = serializers.CharField(max_length=255)
    mime_type = serializers.CharField(max_length=100, required=False, default="text/uri-list")
    file_size_bytes = serializers.IntegerField(min_value=0, required=False, default=0)

    def validate(self, attrs: dict) -> dict:
        # Los archivos físicos deben tener MIME y tamaño reales
        if attrs["file_type"] != FileType.WEB_MODEL:
            if not attrs.get("mime_type") or attrs["mime_type"] == "text/uri-list":
                raise serializers.ValidationError({"mime_type": "Este campo es requerido para archivos físicos."})
            if attrs["file_size_bytes"] < 1:
                raise serializers.ValidationError({"file_size_bytes": "Debe ser mayor a 0 para archivos físicos."})
        return attrs




class CancelOrderSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=1000)


class BulkDeleteOrdersSerializer(serializers.Serializer):
    order_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1,
        max_length=200,
    )


class AdminOrderCreateSerializer(serializers.Serializer):
    # Cliente existente: customer_id. Cliente nuevo (aún sin cuenta): se
    # manda customer_phone + customer_first_name en vez de customer_id — la
    # vista crea la cuenta (o reutiliza la existente si ese teléfono ya
    # estaba registrado, vía RegisterService) antes de crear el pedido.
    customer_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    customer_phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    customer_first_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    customer_last_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    request_type = serializers.ChoiceField(choices=RequestType.choices)
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, default="", allow_blank=True)
    color = serializers.CharField(max_length=100, required=False, default="", allow_blank=True)
    quantity = serializers.IntegerField(min_value=1)
    dimensions_notes = serializers.CharField(required=False, default="", allow_blank=True)
    priority = serializers.ChoiceField(choices=OrderPriority.choices, default=OrderPriority.NORMAL)
    delivery_method = serializers.ChoiceField(choices=DeliveryMethod.choices, default=DeliveryMethod.PICKUP)

    def validate_customer_phone(self, value: str) -> str:
        if not value:
            return value
        try:
            return normalize_mx_phone(value)
        except ValueError as e:
            raise serializers.ValidationError(str(e))

    def validate(self, attrs):
        if attrs.get("customer_id") and attrs.get("customer_phone"):
            raise serializers.ValidationError("Elige cliente existente o cliente nuevo, no ambos.")
        if not attrs.get("customer_id") and not attrs.get("customer_phone"):
            raise serializers.ValidationError("Selecciona un cliente existente o captura los datos de uno nuevo.")
        if attrs.get("customer_phone") and not attrs.get("customer_first_name"):
            raise serializers.ValidationError({"customer_first_name": "Requerido para un cliente nuevo."})
        return attrs


class InternalNoteSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = InternalNote
        fields = ["id", "content", "created_by", "created_by_name", "created_at"]
        read_only_fields = fields

    def get_created_by_name(self, obj) -> str:
        return obj.created_by.first_name if obj.created_by else ""


class CreateInternalNoteSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=2000)


class AdminOrderListSerializer(serializers.ModelSerializer):
    customer_phone = serializers.CharField(source="customer.phone", read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "title",
            "status",
            "priority",
            "payment_status",
            "request_type",
            "delivery_method",
            "customer_phone",
            "created_at",
        ]
