"""
Modelos de la app materials.

Material: filamento o resina disponible para impresión 3D.
"""

import uuid

from django.db import models

from apps.authentication.models import User


class MaterialType(models.TextChoices):
    PLA = "PLA", "PLA"
    PETG = "PETG", "PETG"
    ABS = "ABS", "ABS"
    TPU = "TPU", "TPU"
    RESIN = "RESIN", "Resina"
    OTHER = "OTHER", "Otro"


class Material(models.Model):
    """
    Catálogo de materiales de impresión 3D — a propósito sin inventario en
    gramos (decisión explícita: sin báscula digital, llevar el peso exacto
    por material/color no era realista ni útil). Solo responde "¿qué tengo
    disponible ahora mismo?", con dos niveles de disponible/agotado:

    - in_stock: el material en general (ej. ya no queda nada de PETG Bambu).
    - available_colors: JSONField con lista de objetos
      {"name": str, "in_stock": bool} — cada color se marca disponible o
      agotado por separado.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    name = models.CharField(max_length=100)
    material_type = models.CharField(
        max_length=20,
        choices=MaterialType.choices,
    )
    brand = models.CharField(max_length=100, blank=True, default="")
    available_colors = models.JSONField(default=list)
    price_per_kg = models.DecimalField(max_digits=10, decimal_places=2)
    in_stock = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "materials"
        ordering = ["material_type", "name"]
        indexes = [
            models.Index(fields=["material_type"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self) -> str:
        label = f"{self.brand} {self.name}".strip() if self.brand else self.name
        return f"{label} ({self.material_type})"


class MaterialPriceHistory(models.Model):
    """
    Un renglón por cada cambio de price_per_kg — permite ver cuánto costaba
    un material antes de que el proveedor subiera el precio. Se llena
    automáticamente desde MaterialService, nunca se edita a mano.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    material = models.ForeignKey(
        Material,
        on_delete=models.CASCADE,
        related_name="price_history",
    )

    price_per_kg = models.DecimalField(max_digits=10, decimal_places=2)

    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "material_price_history"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["material", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.material_id} — ${self.price_per_kg}/kg ({self.created_at:%Y-%m-%d})"
