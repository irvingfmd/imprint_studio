"""
Serializers para la app quotes.
"""

from decimal import Decimal

from rest_framework import serializers

from apps.configuration.models import LaborTaskType
from core.phone import normalize_mx_phone

from .models import Quote




class QuoteSerializer(serializers.ModelSerializer):
    """Uso interno/admin — incluye rounding_adjustment (redondeo a peso entero,
    ver _round_up_to_whole_peso en services.py). Nunca exponer al cliente: usar
    QuoteCustomerSerializer."""

    class Meta:
        model = Quote
        fields = [
            "id",
            "order_id",
            "weight_grams",
            "print_time_hours",
            "finish_level",
            "items",
            "material_cost",
            "energy_cost",
            "labor_cost",
            "post_processing_cost",
            "packaging_cost",
            "risk_cost",
            "depreciation_cost",
            "shipping_cost",
            "subtotal",
            "profit_amount",
            "discount_amount",
            "tax_amount",
            "rounding_adjustment",
            "total_price",
            "quote_status",
            "accepted_at",
            "rejected_at",
            "expires_at",
            "created_at",
            "updated_at",
        ]


class QuoteCustomerSerializer(QuoteSerializer):
    """
    Igual que QuoteSerializer pero sin rounding_adjustment — el ajuste de
    redondeo (hacia arriba al peso entero, ver _round_up_to_whole_peso en
    services.py) es una decisión interna de pricing, nunca se le revela al
    cliente. El total (total_price) ya lo incluye, solo se oculta la línea
    que explicaría de dónde salió el centavo/peso de más.
    """

    class Meta(QuoteSerializer.Meta):
        fields = [f for f in QuoteSerializer.Meta.fields if f != "rounding_adjustment"]


class LaborEntryInputSerializer(serializers.Serializer):
    """Línea de mano de obra manual capturada al armar una cotización."""

    task_type_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    worker_name = serializers.CharField(max_length=100, required=False, default="", allow_blank=True)
    hourly_rate = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0"))
    minutes = serializers.DecimalField(max_digits=6, decimal_places=2, min_value=Decimal("0"))




class QuoteItemSerializer(serializers.Serializer):
    """Una pieza de la cotización (renglón del PDF). grams es opcional y solo sirve para repartir el total."""

    name = serializers.CharField(max_length=120)
    quantity = serializers.IntegerField(min_value=1, max_value=1000)
    grams = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0"), required=False, allow_null=True, default=None
    )


class CreateQuoteSerializer(serializers.Serializer):
    weight_grams = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    print_time_hours = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    shipping_cost = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.00"),
        default=Decimal("0.00"),
    )
    printer_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    include_post_processing = serializers.BooleanField(default=True)
    finish_level = serializers.IntegerField(min_value=0, max_value=4, required=False, allow_null=True, default=None)
    labor_entries = LaborEntryInputSerializer(many=True, required=False, default=list)
    items = QuoteItemSerializer(many=True, required=False, default=list, max_length=30)
    profit_margin_percentage = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("0"),
        max_value=Decimal("999.99"),
        required=False,
        allow_null=True,
        default=None,
    )


class AcceptQuoteSerializer(serializers.Serializer):
    PAYMENT_OPTIONS = [("DEPOSIT", "Deposit"), ("FULL_PAYMENT", "Full Payment")]
    payment_option = serializers.ChoiceField(choices=PAYMENT_OPTIONS)
    discount_code = serializers.CharField(required=False, allow_blank=True, allow_null=True, default=None)


class RejectQuoteSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, default="", allow_blank=True)






class PublicLaborTaskTypeSerializer(serializers.ModelSerializer):
    """Catálogo de categorías de mano de obra activas para el cotizador público."""

    class Meta:
        model = LaborTaskType
        fields = ["id", "name"]


class PublicEstimateLineSerializer(serializers.Serializer):
    """Un renglón del desglose que la calculadora pública ya calculó y muestra en pantalla."""

    label = serializers.CharField(max_length=60)
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0"))


class PublicEstimatePdfSerializer(serializers.Serializer):
    """
    Genera el PDF de la calculadora pública a partir de los números que el
    frontend ya calculó (esta herramienta no guarda nada en BD, ver
    PublicManualEstimateView). El backend no recalcula nada — solo maqueta
    en PDF los mismos montos que el visitante ya ve en pantalla.
    """

    project_name = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    quantity = serializers.IntegerField(min_value=1, max_value=100_000, default=1)
    lines = PublicEstimateLineSerializer(many=True)
    subtotal = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))
    margin_percentage = serializers.DecimalField(max_digits=6, decimal_places=2, min_value=Decimal("0"))
    margin_amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))
    tax_percentage = serializers.DecimalField(
        max_digits=6, decimal_places=2, min_value=Decimal("0"), default=Decimal("0")
    )
    tax_amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0"), default=Decimal("0")
    )
    shipping_note = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
    client_total_per_piece = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))
    client_total_batch = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))


class CalculateSerializer(serializers.Serializer):
    weight_grams = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    print_time_hours = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    priority = serializers.ChoiceField(choices=[("NORMAL", "Normal"), ("URGENT", "Urgent"), ("EXPRESS", "Express")])
    shipping_cost = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.00"),
        default=Decimal("0.00"),
    )
    full_payment_selected = serializers.BooleanField(default=False)
    printer_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    include_post_processing = serializers.BooleanField(default=True)
    finish_level = serializers.IntegerField(min_value=0, max_value=4, required=False, allow_null=True, default=None)
    labor_entries = LaborEntryInputSerializer(many=True, required=False, default=list)
    profit_margin_percentage = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("0"),
        max_value=Decimal("999.99"),
        required=False,
        allow_null=True,
        default=None,
    )


class QuickQuotePdfSerializer(CalculateSerializer):
    """
    Mismos campos que CalculateSerializer (misma fórmula oficial) más el
    nombre y teléfono capturados a mano por el admin para un cliente sin
    cuenta ni pedido registrado — ver QuoteCalculatorService.calculate().
    """

    customer_name = serializers.CharField(max_length=150)
    customer_phone = serializers.CharField(max_length=20)
    items = QuoteItemSerializer(many=True, required=False, default=list, max_length=30)

    def validate_customer_phone(self, value: str) -> str:
        try:
            return normalize_mx_phone(value)
        except ValueError as e:
            raise serializers.ValidationError(str(e))
