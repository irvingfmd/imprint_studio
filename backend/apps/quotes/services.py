"""
Servicios para la app quotes.

QuoteCalculatorService: calcula precios según docs/business/05-cost-calculator.md.
QuoteService: crea, acepta, rechaza y expira cotizaciones.
"""

import zipfile
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal, InvalidOperation
from typing import IO, Any
from xml.etree import ElementTree

from django.db import transaction
from django.utils import timezone

from apps.configuration.models import BusinessConfig, LaborTaskType, Printer
from apps.notifications.services import NotificationService
from apps.orders.models import EventType, Order, OrderEvent, OrderPaymentStatus, OrderStatus

from .models import Quote, QuoteLaborEntry, QuoteSnapshot, QuoteStatus


def _round_money(value: Decimal) -> Decimal:
    """Redondea importes monetarios a dos decimales con ROUND_HALF_UP."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _round_up_to_whole_peso(value: Decimal) -> Decimal:
    """
    Redondea el total hacia arriba al peso entero siguiente — decisión
    explícita del usuario (2026-10-06, reemplaza el precio psicológico
    terminado en .99 usado antes): con pago mixto efectivo/transferencia,
    los centavos no aportan nada y en efectivo generan fricción real
    (nadie trae monedas de 90 centavos para completar un .99). Nunca
    cobra menos de lo calculado, el salto máximo es de $0.99.
    Ej: $4,114.27 → $4,115.00. Ya en peso entero no cambia.
    """
    return value.to_integral_value(rounding=ROUND_CEILING).quantize(Decimal("0.01"))


# Niveles de acabado (decisión del dueño, 2026-11-18). Consumibles = peso ×
# post_processing_cost_per_gram × factor; los niveles 3 y 4 suman 10% de merma
# (piezas que se arruinan al lijar/pintar) sobre material + energía + consumibles.
# El tiempo de aplicarlos se cobra en Mano de obra (el frontend lo precarga).
FINISH_CONSUMABLE_FACTOR = {0: Decimal("0"), 1: Decimal("0"), 2: Decimal("1"), 3: Decimal("2"), 4: Decimal("3")}
FINISH_WASTE_PERCENTAGE = {0: Decimal("0"), 1: Decimal("0"), 2: Decimal("0"), 3: Decimal("10"), 4: Decimal("10")}


class QuoteCalculatorService:
    """
    Calcula el precio de una cotización.
    Fórmula oficial: docs/business/05-cost-calculator.md.
    Usa exclusivamente Decimal para toda operación financiera.
    """

    @staticmethod
    def calculate(
        weight_grams: Decimal,
        print_time_hours: Decimal,
        priority: str,
        shipping_cost: Decimal,
        full_payment_selected: bool,
        printer: "Printer | None" = None,
        config: BusinessConfig | None = None,
        include_post_processing: bool = True,
        labor_entries: list[dict] | None = None,
        profit_margin_percentage: Decimal | None = None,
        finish_level: int | None = None,
    ) -> dict:
        """
        Calcula el desglose de costos.
        finish_level (0–4) manda sobre include_post_processing; sin él, el booleano
        equivale a nivel 2 (encendido) o 0 (apagado) — así siguen funcionando los
        endpoints públicos que solo mandan el booleano.
        Si no se pasa config, obtiene el registro activo de BusinessConfig.
        energy_cost = (printer.power_watts / 1000) × horas × tarifa_kwh
        depreciation_cost = (printer.purchase_cost / printer.estimated_lifetime_hours) × horas,
        $0 si la impresora no tiene esos dos datos capturados en su catálogo.
        labor_cost = suma de (minutos / 60) × tarifa_por_hora de cada entrada de
        mano de obra manual (ver docs/business/05-cost-calculator.md). print_time_hours
        ya no participa en labor_cost — solo alimenta energy_cost y depreciation_cost.
        profit_margin_percentage: si se pasa, sobreescribe el margen configurado en
        BusinessConfig solo para esta cotización (no modifica el default global).
        """
        if config is None:
            config = BusinessConfig.objects.filter(is_active=True).first()
            if config is None:
                raise ValueError("No existe configuración de negocio activa.")

        material_cost = (weight_grams / Decimal("1000")) * config.material_cost_per_kg

        if printer is not None:
            energy_cost = (
                (Decimal(printer.power_watts) / Decimal("1000")) * print_time_hours * config.electricity_rate_kwh
            )
        else:
            # Fallback: sin impresora usa solo la tarifa por hora equivalente a 0W
            energy_cost = Decimal("0.00")

        if printer is not None and printer.purchase_cost and printer.estimated_lifetime_hours:
            # Depreciación lineal: costo de compra entre vida útil estimada,
            # prorrateado por las horas que esta pieza ocupó la impresora.
            depreciation_cost = (
                printer.purchase_cost / Decimal(printer.estimated_lifetime_hours)
            ) * print_time_hours
        else:
            # Sin impresora o sin datos de depreciación capturados: $0, no bloquea la cotización.
            depreciation_cost = Decimal("0.00")

        labor_entries_detail = []
        labor_cost = Decimal("0.00")
        for entry in labor_entries or []:
            entry_cost = _round_money((entry["minutes"] / Decimal("60")) * entry["hourly_rate"])
            labor_cost += entry_cost
            labor_entries_detail.append(
                {
                    "task_type_id": entry.get("task_type_id"),
                    "worker_name": entry.get("worker_name", ""),
                    "hourly_rate": entry["hourly_rate"],
                    "minutes": entry["minutes"],
                    "cost": entry_cost,
                }
            )

        if finish_level is None:
            finish_level = 2 if include_post_processing else 0
        if finish_level not in FINISH_CONSUMABLE_FACTOR:
            raise ValueError("El nivel de acabado debe ser de 0 a 4.")

        post_processing_cost = weight_grams * config.post_processing_cost_per_gram * FINISH_CONSUMABLE_FACTOR[finish_level]
        packaging_cost = config.packaging_cost
        risk_cost = (material_cost + energy_cost) * (config.failure_percentage / Decimal("100")) + (
            material_cost + energy_cost + post_processing_cost
        ) * (FINISH_WASTE_PERCENTAGE[finish_level] / Decimal("100"))

        base_cost = (
            material_cost + energy_cost + labor_cost + post_processing_cost
            + packaging_cost + risk_cost + depreciation_cost
        )

        if priority == "NORMAL":
            priority_multiplier = Decimal("1.00")
        elif priority == "URGENT":
            priority_multiplier = config.urgent_multiplier
        elif priority == "EXPRESS":
            priority_multiplier = config.express_multiplier
        else:
            raise ValueError(f"Prioridad inválida: {priority}")

        priority_cost = base_cost * priority_multiplier
        subtotal = priority_cost + shipping_cost
        effective_margin = profit_margin_percentage if profit_margin_percentage is not None else config.profit_margin_percentage
        profit_amount = subtotal * (effective_margin / Decimal("100"))
        total_before_discount = subtotal + profit_amount

        discount_amount = Decimal("0.00")
        if full_payment_selected:
            discount_amount = total_before_discount * (config.full_payment_discount_percentage / Decimal("100"))

        price_before_tax = total_before_discount - discount_amount
        tax_amount = price_before_tax * (config.tax_percentage / Decimal("100"))
        total_price = _round_money(price_before_tax + tax_amount)

        # El total que se cobra sube al peso entero siguiente (ver
        # _round_up_to_whole_peso) — nada de centavos en un pago que puede
        # ser en efectivo. rounding_adjustment queda expuesto como su
        # propia línea en el desglose para que Subtotal + IVA + este
        # ajuste siga sumando exacto al Total.
        rounded_total_price = _round_up_to_whole_peso(total_price)
        rounding_adjustment = rounded_total_price - total_price
        total_price = rounded_total_price

        from apps.production.services import delivery_business_days

        delivery_min, delivery_max = delivery_business_days(
            priority, finish_level, print_time_hours, config.failure_percentage
        )

        return {
            "delivery_days_min": delivery_min,
            "delivery_days_max": delivery_max,
            "material_cost": _round_money(material_cost),
            "energy_cost": _round_money(energy_cost),
            "labor_cost": _round_money(labor_cost),
            "post_processing_cost": _round_money(post_processing_cost),
            "packaging_cost": _round_money(packaging_cost),
            "risk_cost": _round_money(risk_cost),
            "depreciation_cost": _round_money(depreciation_cost),
            "base_cost": _round_money(base_cost),
            "priority_multiplier": priority_multiplier,
            "priority_cost": _round_money(priority_cost),
            "shipping_cost": _round_money(shipping_cost),
            "subtotal": _round_money(subtotal),
            "profit_amount": _round_money(profit_amount),
            "discount_amount": _round_money(discount_amount),
            "tax_amount": _round_money(tax_amount),
            "rounding_adjustment": rounding_adjustment,
            "total_price": total_price,
            "labor_entries_detail": labor_entries_detail,
            "profit_margin_percentage_used": effective_margin,
            "finish_level": finish_level,
            "config": config,
            "printer": printer,
        }


class QuoteService:
    @staticmethod
    @transaction.atomic
    def create_quote(
        order: Order,
        weight_grams: Decimal,
        print_time_hours: Decimal,
        shipping_cost: Decimal,
        created_by,
        printer_id: str | None = None,
        include_post_processing: bool = True,
        labor_entries: list[dict] | None = None,
        profit_margin_percentage: Decimal | None = None,
        finish_level: int | None = None,
        items: list[dict] | None = None,
    ) -> Quote:
        """
        Crea una cotización para el pedido con datos reales de Bambu Studio.
        Invalida cotizaciones PENDING previas del mismo pedido.
        Crea el QuoteSnapshot, las líneas de mano de obra (QuoteLaborEntry)
        y el evento QUOTE_CREATED. Notifica al cliente.
        profit_margin_percentage: override opcional del margen configurado en
        BusinessConfig, válido solo para esta cotización.
        """
        printer: Printer | None = None
        if printer_id:
            try:
                printer = Printer.objects.get(id=printer_id, is_active=True)
            except Printer.DoesNotExist:
                raise ValueError("Impresora no encontrada o inactiva.")

        # Invalida cotizaciones PENDING previas
        Quote.objects.filter(
            order=order,
            quote_status=QuoteStatus.PENDING,
            is_deleted=False,
        ).update(quote_status=QuoteStatus.EXPIRED)

        result = QuoteCalculatorService.calculate(
            weight_grams=weight_grams,
            print_time_hours=print_time_hours,
            priority=order.priority,
            shipping_cost=shipping_cost,
            full_payment_selected=False,
            printer=printer,
            include_post_processing=include_post_processing,
            labor_entries=labor_entries,
            profit_margin_percentage=profit_margin_percentage,
            finish_level=finish_level,
        )
        config: BusinessConfig = result["config"]

        # Las cotizaciones vencen a los 7 días si el cliente no responde.
        quote_expires_at = timezone.now() + timezone.timedelta(days=7)

        quote = Quote.objects.create(
            order=order,
            created_by=created_by,
            printer=printer,
            weight_grams=weight_grams,
            print_time_hours=print_time_hours,
            finish_level=result["finish_level"],
            items=[
                {
                    "name": item["name"],
                    "quantity": item["quantity"],
                    "grams": str(item["grams"]) if item.get("grams") is not None else None,
                }
                for item in items or []
            ],
            material_cost=result["material_cost"],
            energy_cost=result["energy_cost"],
            labor_cost=result["labor_cost"],
            post_processing_cost=result["post_processing_cost"],
            packaging_cost=result["packaging_cost"],
            risk_cost=result["risk_cost"],
            depreciation_cost=result["depreciation_cost"],
            shipping_cost=result["shipping_cost"],
            subtotal=result["subtotal"],
            profit_amount=result["profit_amount"],
            discount_amount=Decimal("0.00"),
            tax_amount=result["tax_amount"],
            rounding_adjustment=result["rounding_adjustment"],
            total_price=result["total_price"],
            quote_status=QuoteStatus.PENDING,
            expires_at=quote_expires_at,
        )

        QuoteSnapshot.objects.create(
            quote=quote,
            material_cost_per_kg=config.material_cost_per_kg,
            electricity_rate_kwh=config.electricity_rate_kwh,
            labor_cost_per_hour=config.labor_cost_per_hour,
            post_processing_cost_per_gram=config.post_processing_cost_per_gram,
            packaging_cost=config.packaging_cost,
            failure_percentage=config.failure_percentage,
            profit_margin_percentage=result["profit_margin_percentage_used"],
            urgent_multiplier=config.urgent_multiplier,
            express_multiplier=config.express_multiplier,
            full_payment_discount_percentage=config.full_payment_discount_percentage,
            tax_percentage=config.tax_percentage,
            printer_name=str(printer) if printer else "",
            printer_power_watts=printer.power_watts if printer else None,
            printer_purchase_cost=printer.purchase_cost if printer else None,
            printer_estimated_lifetime_hours=printer.estimated_lifetime_hours if printer else None,
        )

        if result["labor_entries_detail"]:
            # bulk_create no valida FKs (no llama full_clean) — sin este
            # chequeo, un task_type_id borrado/inválido llega hasta el
            # constraint de la base de datos como IntegrityError (500) en
            # vez de un 400 limpio, y ya después de invalidar las
            # cotizaciones PENDING previas del pedido.
            task_type_ids = {
                entry["task_type_id"] for entry in result["labor_entries_detail"] if entry["task_type_id"]
            }
            if task_type_ids:
                found_ids = set(LaborTaskType.objects.filter(id__in=task_type_ids).values_list("id", flat=True))
                missing = task_type_ids - found_ids
                if missing:
                    raise ValueError(f"Categoría(s) de mano de obra no encontrada(s): {', '.join(str(m) for m in missing)}.")

            QuoteLaborEntry.objects.bulk_create(
                QuoteLaborEntry(
                    quote=quote,
                    task_type_id=entry["task_type_id"],
                    worker_name=entry["worker_name"],
                    hourly_rate=entry["hourly_rate"],
                    minutes=entry["minutes"],
                    cost=entry["cost"],
                )
                for entry in result["labor_entries_detail"]
            )

        # Transición de estado: RECEIVED/PENDING_ANALYSIS → QUOTED
        from apps.production.services import OrderStatusTransitionService

        OrderStatusTransitionService.transition(
            order=order,
            new_status=OrderStatus.QUOTED,
            changed_by=created_by,
            notes=f"Cotización #{str(quote.id)[:8].upper()} generada. Total: ${quote.total_price}",
        )

        OrderEvent.objects.create(
            order=order,
            event_type=EventType.QUOTE_CREATED,
            event_description=f"Cotización creada. Total: ${quote.total_price} MXN.",
            metadata={"quote_id": str(quote.id), "total_price": str(quote.total_price)},
            created_by=created_by,
        )

        transaction.on_commit(lambda: NotificationService.notify_quote_ready(order))

        return quote

    @staticmethod
    @transaction.atomic
    def accept_quote(quote: Quote, payment_option: str, user, discount_code: str | None = None) -> Quote:
        """
        El cliente acepta la cotización — o el admin en su nombre, después de
        que el cliente confirmó por WhatsApp (ningún cliente inicia sesión en
        el sitio, decisión del usuario 2026-10-16). `user` es quien hace clic
        (cliente o admin), no necesariamente el dueño del pedido — por eso el
        descuento/código siempre se atribuye a `order.customer`, nunca a
        `user`, para no romper la validación de códigos personales ni el
        histórico de redenciones.
        Transiciona el pedido a APPROVED → PENDING_DEPOSIT.
        Crea un Payment PENDING con el monto correspondiente.
        discount_code: opcional, se combina con el descuento por pago completo
        (ambos se restan del precio antes de IVA, en ese orden). Lanza
        ValueError si el código no es válido — mismas reglas que
        DiscountService.validate_code (activo, vigente, min_order_amount,
        límite de usos).
        """
        # Bloqueado: un doble envío (reintento de red, doble clic) no debe
        # poder pasar la validación de PENDING dos veces y crear dos Payment
        # para la misma cotización.
        quote = Quote.objects.select_for_update().select_related("order", "snapshot").get(pk=quote.pk)

        if quote.quote_status != QuoteStatus.PENDING:
            raise ValueError(
                f"Solo se puede aceptar una cotización en estado PENDING. Estado actual: {quote.quote_status}"
            )
        if quote.order.customer_id != user.id and not user.is_admin:
            raise ValueError("Solo el propietario del pedido puede aceptar la cotización.")

        order = quote.order
        now = timezone.now()

        # Aplica descuento por pago completo y, si se dio, un código de descuento.
        # Ambos se restan del precio antes de IVA, en ese orden — un código no
        # puede dejar el precio en negativo (DiscountService.calculate_discount
        # ya limita el monto al total sobre el que se aplica). Se resta
        # rounding_adjustment para recuperar el precio exacto antes del
        # redondeo a peso entero (ver _round_up_to_whole_peso) — si no, el
        # descuento se calcularía sobre una base inflada hasta $0.99 de más.
        price_before_tax = quote.total_price - quote.tax_amount - quote.rounding_adjustment
        snapshot = getattr(quote, "snapshot", None)

        full_payment_discount = Decimal("0.00")
        if payment_option == "FULL_PAYMENT" and snapshot is not None:
            full_payment_discount = _round_money(
                price_before_tax * (snapshot.full_payment_discount_percentage / Decimal("100"))
            )
        base_after_full_payment = price_before_tax - full_payment_discount

        code_discount = Decimal("0.00")
        if discount_code:
            from apps.loyalty.services import DiscountService

            code_discount = DiscountService.apply_discount(
                code=discount_code,
                order=order,
                customer=order.customer,
                order_total=base_after_full_payment,
            )

        discount_amount = full_payment_discount + code_discount
        new_base = base_after_full_payment - code_discount
        if discount_amount > 0 and snapshot is not None:
            tax_amount = _round_money(new_base * (snapshot.tax_percentage / Decimal("100")))
        else:
            tax_amount = quote.tax_amount

        if discount_amount > 0:
            # El total cambió por el descuento — se recalcula el redondeo
            # a peso entero sobre el nuevo total (ver _round_up_to_whole_peso).
            exact_total = new_base + tax_amount
            final_total = _round_up_to_whole_peso(exact_total)
            rounding_adjustment = final_total - exact_total
        else:
            # Sin descuento, el total no cambia — conserva su ajuste original.
            final_total = quote.total_price
            rounding_adjustment = quote.rounding_adjustment

        quote.discount_amount = discount_amount
        quote.tax_amount = tax_amount
        quote.rounding_adjustment = rounding_adjustment
        quote.total_price = final_total
        quote.quote_status = QuoteStatus.ACCEPTED
        quote.accepted_at = now
        quote.save(
            update_fields=[
                "discount_amount", "tax_amount", "rounding_adjustment", "total_price",
                "quote_status", "accepted_at", "updated_at",
            ]
        )

        # Monto del pago según modalidad
        from apps.payments.models import Payment, PaymentMethod, PaymentStatus, PaymentType

        if payment_option == "DEPOSIT":
            payment_type = PaymentType.DEPOSIT
            payment_amount = _round_money(final_total / Decimal("2"))
        else:
            payment_type = PaymentType.FULL_PAYMENT
            payment_amount = final_total

        Payment.objects.create(
            order=order,
            amount=payment_amount,
            payment_type=payment_type,
            payment_method=PaymentMethod.BANK_TRANSFER,
            payment_status=PaymentStatus.PENDING,
        )

        # payment_status del pedido → DEPOSIT_PENDING
        order.payment_status = OrderPaymentStatus.DEPOSIT_PENDING
        order.save(update_fields=["payment_status", "updated_at"])

        OrderEvent.objects.create(
            order=order,
            event_type=EventType.QUOTE_ACCEPTED,
            event_description=f"Cotización aceptada. Opción de pago: {payment_option}.",
            metadata={
                "quote_id": str(quote.id),
                "payment_option": payment_option,
                "amount": str(payment_amount),
            },
            created_by=user,
        )

        # Transición de estado según modalidad: FULL_PAYMENT → FULLY_PAID, DEPOSIT → PENDING_DEPOSIT
        from apps.production.services import OrderStatusTransitionService

        next_status = (
            OrderStatus.FULLY_PAID if payment_option == "FULL_PAYMENT" else OrderStatus.PENDING_DEPOSIT
        )
        next_notes = (
            "Pago completo pendiente de confirmación."
            if payment_option == "FULL_PAYMENT"
            else "Esperando anticipo."
        )

        OrderStatusTransitionService.transition(
            order=order,
            new_status=OrderStatus.APPROVED,
            changed_by=user,
            notes=f"Cotización aceptada por el cliente. Opción: {payment_option}.",
        )
        OrderStatusTransitionService.transition(
            order=order,
            new_status=next_status,
            changed_by=user,
            notes=next_notes,
        )

        return quote

    @staticmethod
    @transaction.atomic
    def reject_quote(quote: Quote, user, reason: str = "") -> Quote:
        """El cliente rechaza la cotización — o el admin en su nombre (ver accept_quote)."""
        if quote.quote_status != QuoteStatus.PENDING:
            raise ValueError(
                f"Solo se puede rechazar una cotización en estado PENDING. Estado actual: {quote.quote_status}"
            )
        if quote.order.customer_id != user.id and not user.is_admin:
            raise ValueError("Solo el propietario del pedido puede rechazar la cotización.")

        quote.quote_status = QuoteStatus.REJECTED
        quote.rejected_at = timezone.now()
        quote.save(update_fields=["quote_status", "rejected_at", "updated_at"])

        OrderEvent.objects.create(
            order=quote.order,
            event_type=EventType.QUOTE_REJECTED,
            event_description=f"Cotización rechazada. Razón: {reason or 'Sin especificar.'}",
            metadata={"quote_id": str(quote.id), "reason": reason},
            created_by=user,
        )

        # El pedido regresa a la bandeja de análisis para poder recotizarse.
        from apps.production.services import OrderStatusTransitionService

        OrderStatusTransitionService.transition(
            order=quote.order,
            new_status=OrderStatus.RECEIVED,
            changed_by=user,
            notes=f"Cotización #{str(quote.id)[:8].upper()} rechazada por el cliente.",
        )

        return quote

    @staticmethod
    @transaction.atomic
    def expire_quote(quote: Quote, admin) -> Quote:
        """El administrador marca una cotización como expirada."""
        if quote.quote_status != QuoteStatus.PENDING:
            raise ValueError(
                f"Solo se puede expirar una cotización en estado PENDING. Estado actual: {quote.quote_status}"
            )

        quote.quote_status = QuoteStatus.EXPIRED
        quote.save(update_fields=["quote_status", "updated_at"])

        OrderEvent.objects.create(
            order=quote.order,
            event_type=EventType.STATUS_CHANGED,
            event_description=f"Cotización {quote.id} marcada como expirada.",
            metadata={"quote_id": str(quote.id)},
            created_by=admin,
        )

        # El pedido regresa a la bandeja de análisis para poder recotizarse.
        from apps.production.services import OrderStatusTransitionService

        OrderStatusTransitionService.transition(
            order=quote.order,
            new_status=OrderStatus.RECEIVED,
            changed_by=admin,
            notes=f"Cotización #{str(quote.id)[:8].upper()} marcada como expirada.",
        )

        return quote


class ProfitabilityReportService:
    """
    Ganancia real por impresora, con la misma regla que el dashboard
    (`orders.services.real_profit_by_month`): solo pedidos ENTREGADOS y no
    eliminados; ingreso = lo cobrado sin IVA (total_price − tax_amount, ya con
    descuentos y redondeo); ganancia = ingreso − costo (subtotal).
    "Por material" no es posible: Order/Quote no se ligan al catálogo de Material.
    ponytail: las ventas de existencia no entran aquí (no guardan impresora); sí en el dashboard.
    """

    @staticmethod
    def by_printer() -> list[dict]:
        from django.db.models import Count, F, Sum

        from apps.orders.models import OrderStatus

        rows = list(
            Quote.objects.filter(
                quote_status=QuoteStatus.ACCEPTED,
                is_deleted=False,
                order__is_deleted=False,
                order__status=OrderStatus.DELIVERED,
            )
            .values("printer_id", "printer__name", "printer__brand")
            .annotate(
                quotes_count=Count("id"),
                total_revenue=Sum(F("total_price") - F("tax_amount")),
                total_material_cost=Sum("material_cost"),
                total_energy_cost=Sum("energy_cost"),
                total_labor_cost=Sum("labor_cost"),
                total_depreciation_cost=Sum("depreciation_cost"),
                total_profit=Sum(F("total_price") - F("tax_amount") - F("subtotal")),
                total_print_hours=Sum("print_time_hours"),
            )
            .order_by("-total_profit")
        )

        zero = Decimal("0.00")
        results = []
        for row in rows:
            revenue = row["total_revenue"] or zero
            profit = row["total_profit"] or zero
            hours = row["total_print_hours"] or zero
            margin_percentage = (
                (profit / revenue * Decimal("100")).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
                if revenue > 0
                else Decimal("0.0")
            )
            printer_name = (
                f"{row['printer__brand']} {row['printer__name']}".strip()
                if row["printer_id"]
                else "Sin impresora"
            )
            results.append(
                {
                    "printer_id": str(row["printer_id"]) if row["printer_id"] else None,
                    "printer_name": printer_name,
                    "quotes_count": row["quotes_count"],
                    "total_revenue": revenue,
                    "total_material_cost": row["total_material_cost"] or zero,
                    "total_energy_cost": row["total_energy_cost"] or zero,
                    "total_labor_cost": row["total_labor_cost"] or zero,
                    "total_depreciation_cost": row["total_depreciation_cost"] or zero,
                    "total_profit": profit,
                    "margin_percentage": margin_percentage,
                    "total_print_hours": hours,
                    "profit_per_hour": (profit / hours).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if hours > 0 else None,
                }
            )
        return results


# --- Lector de archivos laminados de Bambu Studio (.gcode.3mf) ---
# Antes vivía en la app catalog (eliminada el 2026-11-19); lo usa el formulario de cotizar.

_SLICE_INFO = "Metadata/slice_info.config"
_SLICE_INFO_MAX_BYTES = 2 * 1024 * 1024
_CENT = Decimal("0.01")
_MILLI = Decimal("0.001")


def _positive(value: str | None) -> bool:
    try:
        return Decimal(value or "0") > 0
    except InvalidOperation:
        return False


def parse_sliced_3mf(file: IO[bytes]) -> list[dict[str, Any]]:
    """
    Lee gramos, tiempo y piezas de cada placa de un .gcode.3mf de Bambu Studio.
    Solo abre slice_info.config (unos KB); nunca extrae el resto del zip.
    """
    not_sliced = "El archivo no está laminado. En Bambu Studio usa Laminar y luego Exportar archivo laminado (.gcode.3mf)."
    try:
        with zipfile.ZipFile(file) as archive:
            try:
                info = archive.getinfo(_SLICE_INFO)
            except KeyError:
                raise ValueError(not_sliced)
            if info.file_size > _SLICE_INFO_MAX_BYTES:
                raise ValueError("El archivo no parece un proyecto de Bambu Studio.")
            raw = archive.read(info)
    except zipfile.BadZipFile:
        raise ValueError("El archivo está dañado o no es un .3mf.")

    try:
        # ponytail: ElementTree de stdlib; el tamaño ya está acotado arriba y
        # el expat de Python 3.14 bloquea la expansión masiva de entidades.
        root = ElementTree.fromstring(raw)
    except ElementTree.ParseError:
        raise ValueError("No se pudo leer la información de laminado del archivo.")

    plates = []
    for plate in root.findall("plate"):
        meta = {m.get("key"): m.get("value") for m in plate.findall("metadata")}
        names = [o.get("name", "") for o in plate.findall("object") if o.get("skipped") != "true"]
        try:
            grams = Decimal(meta.get("weight") or "0")
            seconds = Decimal(meta.get("prediction") or "0")
            index = int(meta.get("index") or 0)
        except (InvalidOperation, ValueError):
            continue
        if not names or grams <= 0 or seconds <= 0:
            continue
        pieces = len(names)
        hours = seconds / 3600
        # Colores con filamento realmente usado en la placa: con 2 o más la pieza ya sale
        # a color (AMS) y no hace falta pintarla.
        colors = sorted(
            {
                (f.get("color") or "").upper()
                for f in plate.findall("filament")
                if f.get("color") and _positive(f.get("used_g"))
            }
        )
        plates.append(
            {
                "plate": index,
                "object_names": names,
                "colors": colors,
                # Bambu marca support_used="true" si la placa lleva soportes: hay que quitarlos a mano
                "has_supports": meta.get("support_used") == "true",
                "pieces": pieces,
                "grams_total": grams.quantize(_CENT),
                "hours_total": hours.quantize(_MILLI),
                "grams_per_piece": (grams / pieces).quantize(_CENT),
                "hours_per_piece": (hours / pieces).quantize(_MILLI),
            }
        )
    if not plates:
        if root.find("plate") is None:
            raise ValueError(not_sliced)
        raise ValueError("El archivo no trae ninguna placa laminada con piezas.")
    return plates
