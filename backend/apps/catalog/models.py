"""
Catálogo de productos propios: cuánto cuesta producir cada pieza y para qué
fecha importante se vende.
"""

from decimal import Decimal

from django.db import models

from core.models import BaseModel


class Season(models.TextChoices):
    """Fechas comerciales de México. La fecha exacta se calcula en services.py."""

    ALL_YEAR = "ALL_YEAR", "Todo el año"
    THREE_KINGS = "THREE_KINGS", "Día de Reyes"
    VALENTINES = "VALENTINES", "San Valentín"
    CHILDRENS_DAY = "CHILDRENS_DAY", "Día del Niño"
    MOTHERS_DAY = "MOTHERS_DAY", "Día de las Madres"
    FATHERS_DAY = "FATHERS_DAY", "Día del Padre"
    INDEPENDENCE = "INDEPENDENCE", "Fiestas patrias"
    DAY_OF_THE_DEAD = "DAY_OF_THE_DEAD", "Halloween y Día de Muertos"
    CHRISTMAS = "CHRISTMAS", "Navidad"


class Product(BaseModel):
    """
    Producto del catálogo. Gramos y horas son por pieza (total de la placa entre
    piezas por placa), tal como salen de Bambu Studio.
    """

    name = models.CharField(max_length=150)
    season = models.CharField(max_length=20, choices=Season.choices, default=Season.ALL_YEAR)
    material = models.ForeignKey(
        "materials.Material", on_delete=models.SET_NULL, null=True, blank=True, related_name="catalog_products"
    )
    printer = models.ForeignKey(
        "configuration.Printer", on_delete=models.SET_NULL, null=True, blank=True, related_name="catalog_products"
    )
    grams_per_piece = models.DecimalField(max_digits=8, decimal_places=2)
    print_hours_per_piece = models.DecimalField(max_digits=8, decimal_places=3)
    pieces_per_plate = models.PositiveSmallIntegerField(default=1)
    labor_minutes_per_piece = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0"))
    # Hilo, gancho, bolsa: lo que se gasta por pieza fuera de la impresora.
    extra_cost_per_piece = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0"))
    # Paquetes a precio de público con descuento: [{"pieces": 4, "discount_percentage": "10"}].
    bundles = models.JSONField(default=list, blank=True)
    # Totales del archivo tal como se capturaron (para que "Editar" muestre lo mismo).
    # Solo informativos: el precio usa los campos por pieza.
    total_grams = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    total_print_hours = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    total_pieces = models.PositiveIntegerField(null=True, blank=True)
    # Piezas ya impresas y listas para vender (sin pedido mínimo, ver 07-market-ceiling.md).
    stock_quantity = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "catalog_products"
        ordering = ["season", "name"]
        indexes = [models.Index(fields=["season", "is_active"])]

    def __str__(self) -> str:
        return self.name


class StockSale(BaseModel):
    """
    Venta de piezas ya impresas (existencia del catálogo). Precio, costo y horas se congelan
    al vender: si después cambian las tarifas, la ganancia de esta venta no se mueve.
    """

    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True, related_name="sales")
    product_name = models.CharField(max_length=150)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)
    print_hours_per_piece = models.DecimalField(max_digits=8, decimal_places=3)
    tier_name = models.CharField(max_length=60, blank=True, default="")
    sold_at = models.DateTimeField()

    class Meta:
        db_table = "catalog_stock_sales"
        ordering = ["-sold_at"]
        indexes = [models.Index(fields=["sold_at"])]


class MarketCeiling(BaseModel):
    """
    Techo de mercado registrado: a cuánto se vende de verdad un producto en Tuxtla
    (regla en docs/business/07-market-ceiling.md, secciones 2 y 11). Es por pieza y con IVA.
    """

    name = models.CharField(max_length=150)
    price_per_piece = models.DecimalField(max_digits=10, decimal_places=2)
    licensed = models.BooleanField(default=False)
    source = models.CharField(max_length=200, blank=True, default="")
    observed_on = models.DateField()
    notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "catalog_market_ceilings"
        ordering = ["name"]


class ExpenseCategory(models.TextChoices):
    FILAMENT = "FILAMENT", "Filamento"
    PARTS = "PARTS", "Refacciones"
    SUPPLIES = "SUPPLIES", "Insumos"
    OTHER = "OTHER", "Otro"


class Expense(BaseModel):
    """Gasto real (lo que pagaste en la tienda), para compararlo con lo que las cotizaciones estiman."""

    spent_on = models.DateField()
    concept = models.CharField(max_length=150)
    category = models.CharField(max_length=20, choices=ExpenseCategory.choices)
    amount = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = "catalog_expenses"
        ordering = ["-spent_on", "-created_at"]
        indexes = [models.Index(fields=["spent_on"])]
