"""
Selectores para la app materials.
"""

from django.db.models import QuerySet

from .models import Material


def get_all_materials(active_only: bool = False, in_stock_only: bool = False) -> QuerySet:
    qs = Material.objects.all()
    if active_only:
        qs = qs.filter(is_active=True)
    if in_stock_only:
        qs = qs.filter(in_stock=True)
    return qs.order_by("material_type", "name")


def get_material_by_id(material_id: str) -> Material | None:
    try:
        return Material.objects.get(id=material_id)
    except Material.DoesNotExist:
        return None
