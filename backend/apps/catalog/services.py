"""
Lógica del catálogo: costo y tres precios por pieza, próximas fechas
comerciales y lectura de archivos laminados de Bambu Studio.
"""

from datetime import date, timedelta
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal
from typing import Any

from apps.configuration.models import BusinessConfig
from apps.configuration.services import tier_margins

from .models import Product, Season

# Márgenes por tipo de cliente (decisión del dueño, 2026-11). Mismos que la calculadora.

# ponytail: 6 semanas fijas para producir y publicar antes de cada fecha;
# volverlo configurable por temporada si alguna necesita más tiempo.
PRODUCTION_LEAD_DAYS = 42

# Fechas fijas (mes, día). Día del Padre se calcula aparte: 3er domingo de junio.
_FIXED_DATES: dict[str, tuple[int, int]] = {
    Season.THREE_KINGS: (1, 6),
    Season.VALENTINES: (2, 14),
    Season.CHILDRENS_DAY: (4, 30),
    Season.MOTHERS_DAY: (5, 10),
    Season.INDEPENDENCE: (9, 15),
    Season.DAY_OF_THE_DEAD: (10, 31),
    Season.CHRISTMAS: (12, 25),
}

_CENT = Decimal("0.01")


def _season_date(season: str, year: int) -> date:
    if season == Season.FATHERS_DAY:
        june_first = date(year, 6, 1)
        first_sunday = june_first + timedelta(days=(6 - june_first.weekday()) % 7)
        return first_sunday + timedelta(weeks=2)
    month, day = _FIXED_DATES[season]
    return date(year, month, day)


def next_season_date(season: str, today: date) -> date:
    """Próxima vez que cae la fecha, contando hoy."""
    this_year = _season_date(season, today.year)
    return this_year if this_year >= today else _season_date(season, today.year + 1)


def get_upcoming_seasons(today: date) -> list[dict[str, Any]]:
    """Fechas comerciales ordenadas por cercanía, con cuándo empezar a producir."""
    counts: dict[str, int] = {}
    for season in Product.objects.filter(is_active=True).values_list("season", flat=True):
        counts[season] = counts.get(season, 0) + 1

    rows = []
    for season in Season:
        if season == Season.ALL_YEAR:
            continue
        event = next_season_date(season, today)
        start = event - timedelta(days=PRODUCTION_LEAD_DAYS)
        rows.append(
            {
                "season": season.value,
                "label": season.label,
                "date": event,
                "days_left": (event - today).days,
                "start_production_on": start,
                "should_be_producing": today >= start,
                "product_count": counts.get(season.value, 0),
            }
        )
    return sorted(rows, key=lambda r: r["date"])


def calculate_product_prices(product: Product, config: BusinessConfig | None) -> dict[str, Any]:
    """
    Costo real por pieza y los tres precios. Toma las tarifas de BusinessConfig
    (luz, mano de obra, % de fallas) y de la impresora (watts, depreciación).
    Sin BusinessConfig solo cuenta material, depreciación y extras.
    """
    grams = product.grams_per_piece
    hours = product.print_hours_per_piece

    if product.material:
        price_per_kg = product.material.price_per_kg
    else:
        price_per_kg = config.material_cost_per_kg if config else Decimal("0")
    material = grams / 1000 * price_per_kg

    energy = Decimal("0")
    depreciation = Decimal("0")
    printer = product.printer
    if printer:
        if config:
            energy = hours * Decimal(printer.power_watts) / 1000 * config.electricity_rate_kwh
        if printer.purchase_cost and printer.estimated_lifetime_hours:
            depreciation = hours * printer.purchase_cost / printer.estimated_lifetime_hours

    failure_pct = config.failure_percentage if config else Decimal("0")
    labor_rate = config.labor_cost_per_hour if config else Decimal("0")
    waste = (material + energy + depreciation) * failure_pct / 100
    labor = product.labor_minutes_per_piece / 60 * labor_rate
    cost = material + energy + depreciation + waste + labor + product.extra_cost_per_piece

    def money(value: Decimal) -> Decimal:
        return value.quantize(_CENT, rounding=ROUND_HALF_UP)

    def up_to_peso(value: Decimal) -> Decimal:
        # Igual que las cotizaciones: hacia arriba al peso entero.
        return value.to_integral_value(rounding=ROUND_CEILING)

    # Un precio por cada tipo de cliente activo (la misma fuente que al cotizar).
    tiers = [
        {"name": t["name"], "margin": t["margin"], "price": up_to_peso(cost * (1 + t["margin"] / 100))}
        for t in tier_margins(config)
    ]
    lowest_price = min(t["price"] for t in tiers)

    # Paquetes: precio del primer tipo de cliente (el de arriba en Configuración) con
    # descuento por volumen. Se marca si la pieza queda abajo del precio más bajo.
    public_exact = cost * (1 + tiers[0]["margin"] / 100)
    bundles = []
    for bundle in product.bundles:
        pieces = int(bundle["pieces"])
        discount = Decimal(str(bundle["discount_percentage"]))
        total = up_to_peso(public_exact * pieces * (1 - discount / 100))
        per_piece = money(total / pieces)
        bundles.append(
            {
                "pieces": pieces,
                "discount_percentage": discount,
                "total": total,
                "per_piece": per_piece,
                "savings": tiers[0]["price"] * pieces - total,
                "below_lowest_price": per_piece < lowest_price,
            }
        )

    return {
        "breakdown": {
            "material": money(material),
            "energy": money(energy),
            "depreciation": money(depreciation),
            "waste": money(waste),
            "labor": money(labor),
            "extra": money(product.extra_cost_per_piece),
        },
        "cost": money(cost),
        # [{name, margin, price}] por tipo de cliente activo.
        "tiers": tiers,
        "bundles": bundles,
    }




def sell_from_stock(product_id, quantity: int, unit_price: Decimal, tier_name: str, config: BusinessConfig | None):
    """
    Vende piezas de la existencia: resta la cantidad y guarda la venta con el costo de hoy.
    Bloquea la fila del producto para que dos ventas al mismo tiempo no vendan piezas que no hay.
    """
    from django.db import transaction
    from django.utils import timezone

    from .models import StockSale

    with transaction.atomic():
        product = Product.objects.select_for_update().select_related("material", "printer").filter(id=product_id).first()
        if product is None:
            raise LookupError("Producto no encontrado.")
        if quantity > product.stock_quantity:
            raise ValueError(f"Solo hay {product.stock_quantity} en existencia.")
        product.stock_quantity -= quantity
        product.save(update_fields=["stock_quantity", "updated_at"])
        return StockSale.objects.create(
            product=product,
            product_name=product.name,
            quantity=quantity,
            unit_price=unit_price,
            unit_cost=calculate_product_prices(product, config)["cost"],
            print_hours_per_piece=product.print_hours_per_piece,
            tier_name=tier_name,
            sold_at=timezone.now(),
        )


def undo_stock_sale(sale_id) -> None:
    """Deshace una venta registrada por error: borra la venta y regresa las piezas a la existencia."""
    from django.db import transaction

    from .models import StockSale

    with transaction.atomic():
        sale = StockSale.objects.select_for_update().filter(id=sale_id).first()
        if sale is None:
            raise LookupError("Venta no encontrada.")
        if sale.product_id:
            product = Product.objects.select_for_update().get(id=sale.product_id)
            product.stock_quantity += sale.quantity
            product.save(update_fields=["stock_quantity", "updated_at"])
        sale.delete()


# Un techo de más de 3 meses se usa pero se marca POR ACTUALIZAR (07-market-ceiling.md, sección 2).
CEILING_FRESH_DAYS = 90


def ceiling_origin(observed_on: date, today: date) -> str:
    """Origen A (validado hace menos de 3 meses) o B (más viejo, POR ACTUALIZAR)."""
    return "A" if (today - observed_on).days <= CEILING_FRESH_DAYS else "B"


def expense_summary(today: date) -> dict[str, Any]:
    """
    Gastos reales de los últimos 6 meses por mes, y filamento comprado contra el costo de
    material que cobraron las cotizaciones de pedidos entregados en esos mismos 6 meses.
    ponytail: compara totales de 6 meses (un carrete se compra un mes y se gasta en otros);
    las ventas de existencia no guardan su costo de material por separado, no entran.
    """
    from django.db.models import Sum
    from django.db.models.functions import TruncMonth

    from apps.orders.models import OrderStatus
    from apps.quotes.models import Quote, QuoteStatus

    from .models import Expense, ExpenseCategory

    month = today.month - 5
    year = today.year
    while month <= 0:
        month += 12
        year -= 1
    since = date(year, month, 1)

    recent = Expense.objects.filter(spent_on__gte=since)
    by_month = (
        recent.annotate(month=TruncMonth("spent_on")).values("month").annotate(total=Sum("amount")).order_by("month")
    )
    filament = recent.filter(category=ExpenseCategory.FILAMENT).aggregate(t=Sum("amount"))["t"] or Decimal("0")
    charged = (
        Quote.objects.filter(
            quote_status=QuoteStatus.ACCEPTED,
            is_deleted=False,
            order__is_deleted=False,
            order__status=OrderStatus.DELIVERED,
            order__delivered_at__date__gte=since,
        ).aggregate(t=Sum("material_cost"))["t"]
        or Decimal("0")
    )
    cents = Decimal("0.01")
    return {
        "since": since.isoformat(),
        "by_month": [{"month": r["month"].strftime("%Y-%m"), "total": str(Decimal(r["total"]).quantize(cents))} for r in by_month],
        "filament_spent": str(Decimal(filament).quantize(cents)),
        "material_charged": str(Decimal(charged).quantize(cents)),
    }
