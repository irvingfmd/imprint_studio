"""Serializers de la app catalog."""

from decimal import Decimal
from typing import Any

from rest_framework import serializers

from .models import Expense, MarketCeiling, Product, StockSale
from .services import calculate_product_prices


MAX_BUNDLES = 6


class BundleSerializer(serializers.Serializer):
    """Un paquete: cuántas piezas y qué descuento sobre el precio de público."""

    pieces = serializers.IntegerField(min_value=2, max_value=500)
    discount_percentage = serializers.DecimalField(
        max_digits=4, decimal_places=1, min_value=Decimal("0"), max_value=Decimal("90")
    )


class ProductSerializer(serializers.ModelSerializer):
    """Producto con su costo y tres precios. Espera `config` (BusinessConfig) en el contexto."""

    bundles = serializers.ListField(child=BundleSerializer(), required=False)
    season_label = serializers.CharField(source="get_season_display", read_only=True)
    material_name = serializers.CharField(source="material.name", read_only=True, default=None)
    printer_name = serializers.CharField(source="printer.name", read_only=True, default=None)
    pricing = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "season",
            "season_label",
            "material",
            "material_name",
            "printer",
            "printer_name",
            "grams_per_piece",
            "print_hours_per_piece",
            "pieces_per_plate",
            "total_grams",
            "total_print_hours",
            "total_pieces",
            "labor_minutes_per_piece",
            "extra_cost_per_piece",
            "bundles",
            "stock_quantity",
            "notes",
            "is_active",
            "pricing",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {
            "grams_per_piece": {"min_value": Decimal("0.01")},
            "print_hours_per_piece": {"min_value": Decimal("0.001")},
            "pieces_per_plate": {"min_value": 1},
            "labor_minutes_per_piece": {"min_value": Decimal("0")},
            "extra_cost_per_piece": {"min_value": Decimal("0")},
        }

    def validate_bundles(self, value: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if len(value) > MAX_BUNDLES:
            raise serializers.ValidationError(f"Máximo {MAX_BUNDLES} paquetes por producto.")
        pieces = [b["pieces"] for b in value]
        if len(pieces) != len(set(pieces)):
            raise serializers.ValidationError("Hay dos paquetes con la misma cantidad de piezas.")
        # Se guarda en JSON: el Decimal va como texto para no perder precisión.
        return [
            {"pieces": b["pieces"], "discount_percentage": str(b["discount_percentage"])}
            for b in sorted(value, key=lambda b: b["pieces"])
        ]

    def get_pricing(self, obj: Product) -> dict[str, Any]:
        return calculate_product_prices(obj, self.context.get("config"))


class StockSaleInputSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1)
    unit_price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0"))
    tier_name = serializers.CharField(max_length=60, required=False, allow_blank=True, default="")


class StockSaleSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockSale
        fields = ["id", "product", "product_name", "quantity", "unit_price", "unit_cost", "tier_name", "sold_at"]


class MarketCeilingSerializer(serializers.ModelSerializer):
    origin = serializers.SerializerMethodField()

    class Meta:
        model = MarketCeiling
        fields = ["id", "name", "price_per_piece", "licensed", "source", "observed_on", "notes", "origin"]
        read_only_fields = ["id"]
        extra_kwargs = {"price_per_piece": {"min_value": Decimal("0.01")}}

    def get_origin(self, obj: MarketCeiling) -> str:
        from django.utils import timezone

        from .services import ceiling_origin

        return ceiling_origin(obj.observed_on, timezone.localdate())


class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ["id", "spent_on", "concept", "category", "amount"]
        read_only_fields = ["id"]
        extra_kwargs = {"amount": {"min_value": Decimal("0.01")}}
