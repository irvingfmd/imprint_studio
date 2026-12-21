"""
Servicios para la app materials.
"""

from django.db import transaction

from .models import Material, MaterialPriceHistory


class MaterialService:
    @staticmethod
    @transaction.atomic
    def create_material(data: dict, changed_by=None) -> Material:
        material = Material.objects.create(
            name=data["name"],
            material_type=data["material_type"],
            brand=data.get("brand", ""),
            available_colors=data.get("available_colors", []),
            price_per_kg=data["price_per_kg"],
            in_stock=data.get("in_stock", True),
            is_active=data.get("is_active", True),
        )
        MaterialPriceHistory.objects.create(
            material=material,
            price_per_kg=material.price_per_kg,
            changed_by=changed_by,
        )
        return material

    @staticmethod
    @transaction.atomic
    def update_material(material: Material, data: dict, changed_by=None) -> Material:
        old_price = material.price_per_kg
        for field in ("name", "material_type", "brand", "available_colors", "price_per_kg", "in_stock", "is_active"):
            if field in data:
                setattr(material, field, data[field])
        material.save()

        if "price_per_kg" in data and data["price_per_kg"] != old_price:
            MaterialPriceHistory.objects.create(
                material=material,
                price_per_kg=material.price_per_kg,
                changed_by=changed_by,
            )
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

    @staticmethod
    def delete_materials(material_ids: list[str]) -> dict:
        """
        Elimina varios materiales a la vez (selección múltiple en el panel
        admin) — no es una sola transacción: cada material se borra de
        forma independiente, así que si uno falla (no encontrado) los
        demás igual se eliminan. Mismo patrón que
        OrderService.delete_orders(). Sin bloqueo de negocio: Material no
        tiene ninguna FK RESTRICT apuntándole (MaterialPriceHistory es
        CASCADE), así que no hay un "no se puede eliminar" posible aquí
        más allá de que ya no exista.
        """
        deleted: list[str] = []
        failed: list[dict] = []
        for material_id in material_ids:
            try:
                material = Material.objects.get(pk=material_id)
            except Material.DoesNotExist:
                failed.append({"id": str(material_id), "reason": "Material no encontrado."})
                continue
            material.delete()
            deleted.append(str(material_id))
        return {"deleted": deleted, "failed": failed}
