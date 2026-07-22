"""
Serializers para la app quotes.
"""

from decimal import Decimal

from rest_framework import serializers

from apps.configuration.models import LaborTaskType, Printer

from .models import Quote, QuoteLaborEntry, QuoteSnapshot


class QuoteSnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuoteSnapshot
        fields = [
            "material_cost_per_kg",
            "electricity_rate_kwh",
            "labor_cost_per_hour",
            "post_processing_cost_per_gram",
            "packaging_cost",
            "failure_percentage",
            "profit_margin_percentage",
            "urgent_multiplier",
            "express_multiplier",
            "full_payment_discount_percentage",
            "tax_percentage",
            "printer_name",
            "printer_power_watts",
            "printer_purchase_cost",
            "printer_estimated_lifetime_hours",
            "created_at",
        ]


class QuoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Quote
        fields = [
            "id",
            "order_id",
            "weight_grams",
            "print_time_hours",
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
            "total_price",
            "quote_status",
            "accepted_at",
            "rejected_at",
            "expires_at",
            "created_at",
            "updated_at",
        ]


class LaborEntryInputSerializer(serializers.Serializer):
    """Línea de mano de obra manual capturada al armar una cotización."""

    task_type_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    worker_name = serializers.CharField(max_length=100, required=False, default="", allow_blank=True)
    hourly_rate = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0"))
    minutes = serializers.DecimalField(max_digits=6, decimal_places=2, min_value=Decimal("0"))


class QuoteLaborEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = QuoteLaborEntry
        fields = ["id", "task_type", "worker_name", "hourly_rate", "minutes", "cost", "created_at"]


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


class AcceptQuoteSerializer(serializers.Serializer):
    PAYMENT_OPTIONS = [("DEPOSIT", "Deposit"), ("FULL_PAYMENT", "Full Payment")]
    payment_option = serializers.ChoiceField(choices=PAYMENT_OPTIONS)


class RejectQuoteSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, default="", allow_blank=True)


class PublicManualEstimateSerializer(serializers.Serializer):
    """
    Estimado público sin archivo STL — para quien ya conoce el peso y el
    tiempo de impresión de su pieza (o lo consiguió por otro medio) y no
    tiene el archivo a la mano. A petición explícita del usuario, expone el
    mismo formulario completo que usa el admin para cotizar (peso, tiempo,
    impresora, envío, post-procesado, margen de ganancia, mano de obra
    itemizada) — nada se precarga con valores de BusinessConfig, todo lo
    llena la persona que cotiza. Como no se guarda nada en BD, no hay riesgo
    real en exponer estos campos: cada quien solo ve el número que resulta
    de lo que escribió, nunca el default configurado del negocio. Prioridad
    siempre NORMAL.
    """

    weight_grams = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    print_time_hours = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    shipping_cost = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.00"), default=Decimal("0.00")
    )
    include_post_processing = serializers.BooleanField(default=False)
    printer_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    profit_margin_percentage = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("0"),
        max_value=Decimal("999.99"),
        required=False,
        allow_null=True,
        default=None,
    )
    labor_entries = LaborEntryInputSerializer(many=True, required=False, default=list)


class PublicPrinterSerializer(serializers.ModelSerializer):
    """Catálogo de impresoras activas para el selector del cotizador público — sin datos internos."""

    class Meta:
        model = Printer
        fields = ["id", "name", "brand", "power_watts"]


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
