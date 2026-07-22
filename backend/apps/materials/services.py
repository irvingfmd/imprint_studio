"""
Servicios para la app materials.
"""

from django.db import transaction

from .models import Material


class MaterialService:
    @staticmethod
    @transaction.atomic
    def create_material(data: dict) -> Material:
        return Material.objects.create(
            name=data["name"],
            material_type=data["material_type"],
            brand=data.get("brand", ""),
            available_colors=data.get("available_colors", []),
            price_per_kg=data["price_per_kg"],
            in_stock=data.get("in_stock", True),
            is_active=data.get("is_active", True),
        )

    @staticmethod
    @transaction.atomic
    def update_material(material: Material, data: dict) -> Material:
        for field in ("name", "material_type", "brand", "available_colors", "price_per_kg", "in_stock", "is_active"):
            if field in data:
                setattr(material, field, data[field])
        material.save()
        return material

    @staticmethod
    @transaction.atomic
    def set_material_stock(material: Material, in_stock: bool) -> Material:
        """Marca el material completo como disponible o agotado."""
        material.in_stock = in_stock
        material.save(update_fields=["in_stock", "updated_at"])
        return material

    @staticmethod
    @transaction.atomic
    def set_color_stock(material: Material, color_name: str, in_stock: bool) -> Material:
        """Marca un color existente como disponible o agotado."""
        colors = material.available_colors or []
        for color in colors:
            if isinstance(color, dict) and color.get("name") == color_name:
                color["in_stock"] = in_stock
                break
        else:
            raise ValueError(f"El color «{color_name}» no está en la lista de este material.")

        material.available_colors = colors
        material.save(update_fields=["available_colors", "updated_at"])
        return material
