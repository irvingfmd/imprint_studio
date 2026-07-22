"""
Servicios para la app quotes.

QuoteCalculatorService: calcula precios según docs/business/05-cost-calculator.md.
QuoteService: crea, acepta, rechaza y expira cotizaciones.
"""

from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone

from apps.configuration.models import BusinessConfig, LaborTaskType, Printer
from apps.notifications.services import NotificationService
from apps.orders.models import EventType, Order, OrderEvent, OrderPaymentStatus, OrderStatus

from .models import Quote, QuoteLaborEntry, QuoteSnapshot, QuoteStatus


def _round_money(value: Decimal) -> Decimal:
    """Redondea importes monetarios a dos decimales con ROUND_HALF_UP."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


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
    ) -> dict:
        """
        Calcula el desglose de costos.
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

        post_processing_cost = (weight_grams * config.post_processing_cost_per_gram) if include_post_processing else Decimal("0.00")
        packaging_cost = config.packaging_cost
        risk_cost = (material_cost + energy_cost) * (config.failure_percentage / Decimal("100"))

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
        total_price = price_before_tax + tax_amount

        return {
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
            "total_price": _round_money(total_price),
            "labor_entries_detail": labor_entries_detail,
            "profit_margin_percentage_used": effective_margin,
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
    def accept_quote(quote: Quote, payment_option: str, user) -> Quote:
        """
        El cliente acepta la cotización.
        Transiciona el pedido a APPROVED → PENDING_DEPOSIT.
        Crea un Payment PENDING con el monto correspondiente.
        """
        # Bloqueado: un doble envío (reintento de red, doble clic) no debe
        # poder pasar la validación de PENDING dos veces y crear dos Payment
        # para la misma cotización.
        quote = Quote.objects.select_for_update().select_related("order", "snapshot").get(pk=quote.pk)

        if quote.quote_status != QuoteStatus.PENDING:
            raise ValueError(
                f"Solo se puede aceptar una cotización en estado PENDING. Estado actual: {quote.quote_status}"
            )
        if quote.order.customer_id != user.id:
            raise ValueError("Solo el propietario del pedido puede aceptar la cotización.")

        order = quote.order
        now = timezone.now()

        # Aplica descuento para pago completo
        discount_amount = Decimal("0.00")
        tax_amount = quote.tax_amount
        if payment_option == "FULL_PAYMENT":
            try:
                snapshot = quote.snapshot
                price_before_tax = quote.total_price - quote.tax_amount
                discount_amount = _round_money(
                    price_before_tax * (snapshot.full_payment_discount_percentage / Decimal("100"))
                )
                new_base = price_before_tax - discount_amount
                tax_amount = _round_money(new_base * (snapshot.tax_percentage / Decimal("100")))
            except Quote.snapshot.RelatedObjectDoesNotExist:
                pass

        final_total = quote.total_price - quote.tax_amount - discount_amount + tax_amount
        quote.discount_amount = discount_amount
        quote.tax_amount = tax_amount
        quote.total_price = final_total
        quote.quote_status = QuoteStatus.ACCEPTED
        quote.accepted_at = now
        quote.save(update_fields=["discount_amount", "tax_amount", "total_price", "quote_status", "accepted_at", "updated_at"])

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
        """El cliente rechaza la cotización."""
        if quote.quote_status != QuoteStatus.PENDING:
            raise ValueError(
                f"Solo se puede rechazar una cotización en estado PENDING. Estado actual: {quote.quote_status}"
            )
        if quote.order.customer_id != user.id:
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
