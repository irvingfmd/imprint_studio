"""
Serializers para la app materials.
"""

from decimal import Decimal

from rest_framework import serializers

from .models import Material, MaterialPriceHistory, MaterialType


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


class BulkDeleteMaterialsSerializer(serializers.Serializer):
    material_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1,
        max_length=200,
    )


class MaterialPriceHistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = MaterialPriceHistory
        fields = ["id", "price_per_kg", "changed_by_name", "created_at"]
        read_only_fields = fields

    def get_changed_by_name(self, obj) -> str:
        return obj.changed_by.first_name if obj.changed_by else ""
