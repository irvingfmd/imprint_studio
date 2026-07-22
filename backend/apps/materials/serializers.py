"""
Serializers para la app materials.
"""

from decimal import Decimal

from rest_framework import serializers

from .models import Material, MaterialType


class ColorEntrySerializer(serializers.Serializer):
    name = serializers.CharField(max_length=50)
    in_stock = serializers.BooleanField(default=True)


class MaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Material
        fields = [
            "id",
            "name",
            "material_type",
            "brand",
            "available_colors",
            "price_per_kg",
            "in_stock",
            "is_active",
            "created_at",
            "updated_at",
        ]


class PublicMaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Material
        fields = [
            "id",
            "name",
            "material_type",
            "brand",
            "available_colors",
            "price_per_kg",
        ]


class CreateUpdateMaterialSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    material_type = serializers.ChoiceField(choices=MaterialType.choices)
    brand = serializers.CharField(max_length=100, required=False, default="", allow_blank=True)
    available_colors = serializers.ListField(
        child=ColorEntrySerializer(),
        required=False,
        default=list,
    )
    price_per_kg = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    in_stock = serializers.BooleanField(default=True)
    is_active = serializers.BooleanField(default=True)


class ToggleColorStockSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=50)
    in_stock = serializers.BooleanField()


class ToggleMaterialStockSerializer(serializers.Serializer):
    in_stock = serializers.BooleanField()
