"""
Jobs del scheduler para la app orders.
"""

import logging
from datetime import timedelta

from django.db.models import OuterRef, Subquery
from django.utils import timezone

logger = logging.getLogger(__name__)


def expire_pending_quotes() -> None:
    """
    Expira cotizaciones PENDING que superaron su expires_at.
    Corre diariamente.
    """
    from apps.orders.models import EventType, OrderEvent
    from apps.quotes.models import Quote, QuoteStatus

    expired_qs = Quote.objects.filter(
        quote_status=QuoteStatus.PENDING,
        expires_at__lt=timezone.now(),
        is_deleted=False,
    )

    count = 0
    for quote in expired_qs:
        try:
            quote.quote_status = QuoteStatus.EXPIRED
            quote.save(update_fields=["quote_status", "updated_at"])
            OrderEvent.objects.create(
                order=quote.order,
                event_type=EventType.STATUS_CHANGED,
                event_description=f"Cotización {quote.id} expirada automáticamente.",
                metadata={"quote_id": str(quote.id)},
                created_by=None,
            )
            count += 1
        except Exception as exc:
            logger.error("Error al expirar cotización %s: %s", quote.id, exc)

    if count:
        logger.info("Scheduler: %d cotización(es) expirada(s) automáticamente.", count)


def cancel_expired_deposits() -> None:
    """
    Cancela pedidos en PENDING_DEPOSIT que superaron deposit_deadline_hours.
    Fuente: docs/appendices/status-flow.md — Cancelación Automática por Vencimiento de Anticipo.
    """
    from apps.configuration.selectors import get_active_business_config
    from apps.orders.models import Order, OrderStatus
    from apps.production.models import ProductionHistory
    from apps.production.services import OrderStatusTransitionService

    config = get_active_business_config()
    if not config:
        logger.warning("cancel_expired_deposits: sin BusinessConfig activa, abortando.")
        return

    hours = int(config.deposit_deadline_hours)
    deadline = timezone.now() - timedelta(hours=hours)

    # Fecha en que cada pedido entró a PENDING_DEPOSIT (registro más reciente)
    pending_since_sq = (
        ProductionHistory.objects.filter(
            order=OuterRef("pk"),
            new_status=OrderStatus.PENDING_DEPOSIT,
        )
        .order_by("-changed_at")
        .values("changed_at")[:1]
    )

    expired = (
        Order.objects.filter(status=OrderStatus.PENDING_DEPOSIT, is_deleted=False)
        .annotate(pending_since=Subquery(pending_since_sq))
        .filter(pending_since__lt=deadline)
    )

    cancelled = 0
    for order in expired:
        try:
            OrderStatusTransitionService.cancel_order(
                order=order,
                cancelled_by=None,
                reason=f"Cancelación automática: anticipo no recibido en {hours} h.",
            )
            cancelled += 1
            logger.info("Pedido %s cancelado por vencimiento de anticipo.", order.id)
        except Exception as exc:
            logger.error("Error al cancelar pedido %s automáticamente: %s", order.id, exc)

    if cancelled:
        logger.info("Scheduler: %d pedido(s) cancelado(s) por vencimiento de anticipo.", cancelled)


def remind_pending_deposits() -> None:
    """
    Envía recordatorio a clientes con anticipo pendiente a 24h de vencerse.
    Solo notifica una vez por pedido (verifica que no se haya enviado antes).
    """
    from django.db import IntegrityError, transaction

    from apps.configuration.selectors import get_active_business_config
    from apps.notifications.services import NotificationService
    from apps.orders.models import EventType, Order, OrderEvent, OrderStatus
    from apps.production.models import ProductionHistory

    config = get_active_business_config()
    if not config:
        return

    hours = int(config.deposit_deadline_hours)
    reminder_hours = 24
    if hours <= reminder_hours:
        return

    threshold = timezone.now() - timedelta(hours=hours - reminder_hours)

    pending_since_sq = (
        ProductionHistory.objects.filter(
            order=OuterRef("pk"),
            new_status=OrderStatus.PENDING_DEPOSIT,
        )
        .order_by("-changed_at")
        .values("changed_at")[:1]
    )

    due_soon = (
        Order.objects.filter(status=OrderStatus.PENDING_DEPOSIT, is_deleted=False)
        .annotate(pending_since=Subquery(pending_since_sq))
        .filter(pending_since__lt=threshold)
    )

    sent = 0
    for order in due_soon:
        already_reminded = OrderEvent.objects.filter(
            order=order,
            event_type=EventType.DEPOSIT_REMINDER,
        ).exists()
        if already_reminded:
            continue

        # Se reclama el envío ANTES de notificar (constraint
        # unique_deposit_reminder_per_order) — es la defensa real contra el
        # envío duplicado cuando el scheduler corre en más de un worker de
        # gunicorn a la vez; el chequeo already_reminded de arriba solo cubre
        # el caso común, no la carrera. Si el envío falla después, se borra
        # el reclamo para que la siguiente corrida (6h) reintente.
        try:
            with transaction.atomic():
                event = OrderEvent.objects.create(
                    order=order,
                    event_type=EventType.DEPOSIT_REMINDER,
                    event_description="Recordatorio de anticipo enviado automáticamente.",
                    metadata={"hours_remaining": reminder_hours},
                    created_by=None,
                )
        except IntegrityError:
            continue

        try:
            NotificationService.notify_deposit_reminder(order, reminder_hours)
            sent += 1
        except Exception as exc:
            logger.error("Error al enviar recordatorio para pedido %s: %s", order.id, exc)
            event.delete()

    if sent:
        logger.info("Scheduler: %d recordatorio(s) de anticipo enviado(s).", sent)


def notify_overdue_balances() -> None:
    """
    Avisa a los administradores de pedidos en PENDING_BALANCE que superaron
    balance_deadline_days sin liquidarse. Nunca cancela — la regla oficial
    (docs/business/06-payments-and-refunds.md) exige intervención humana
    para el saldo, a diferencia del anticipo. Solo notifica una vez por
    pedido.
    """
    from django.db import IntegrityError, transaction

    from apps.configuration.selectors import get_active_business_config
    from apps.notifications.services import NotificationService
    from apps.orders.models import EventType, Order, OrderEvent, OrderStatus
    from apps.production.models import ProductionHistory

    config = get_active_business_config()
    if not config:
        return

    days = int(config.balance_deadline_days)
    deadline = timezone.now() - timedelta(days=days)

    pending_since_sq = (
        ProductionHistory.objects.filter(
            order=OuterRef("pk"),
            new_status=OrderStatus.PENDING_BALANCE,
        )
        .order_by("-changed_at")
        .values("changed_at")[:1]
    )

    overdue = (
        Order.objects.filter(status=OrderStatus.PENDING_BALANCE, is_deleted=False)
        .annotate(pending_since=Subquery(pending_since_sq))
        .filter(pending_since__lt=deadline)
    )

    sent = 0
    for order in overdue:
        already_notified = OrderEvent.objects.filter(
            order=order,
            event_type=EventType.BALANCE_OVERDUE_NOTIFIED,
        ).exists()
        if already_notified:
            continue

        try:
            with transaction.atomic():
                event = OrderEvent.objects.create(
                    order=order,
                    event_type=EventType.BALANCE_OVERDUE_NOTIFIED,
                    event_description="Administradores notificados de saldo vencido.",
                    metadata={"days_overdue": days},
                    created_by=None,
                )
        except IntegrityError:
            continue

        try:
            NotificationService.notify_admin_balance_overdue(order, days)
            sent += 1
        except Exception as exc:
            logger.error("Error al notificar saldo vencido del pedido %s: %s", order.id, exc)
            event.delete()

    if sent:
        logger.info("Scheduler: %d aviso(s) de saldo vencido enviado(s) a administradores.", sent)
