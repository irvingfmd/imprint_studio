"""
Servicios para la app production.

OrderStatusTransitionService: gestiona las transiciones de estado de pedidos.
Fuente oficial de transiciones: docs/appendices/status-flow.md
En caso de conflicto con otro documento, status-flow.md prevalece.
"""

from django.db import transaction
from django.utils import timezone

from apps.notifications.services import NotificationService
from apps.orders.models import (
    EventType,
    Order,
    OrderEvent,
    OrderPaymentStatus,
    OrderStatus,
)

from .models import ProductionHistory

# Matriz completa de transiciones válidas — fuente: docs/appendices/status-flow.md
VALID_TRANSITIONS: dict[str, list[str]] = {
    OrderStatus.RECEIVED: [OrderStatus.QUOTED, OrderStatus.CANCELLED],
    OrderStatus.PENDING_ANALYSIS: [OrderStatus.QUOTED, OrderStatus.CANCELLED],
    # QUOTED → RECEIVED: cuando la cotización vigente se rechaza o expira, el
    # pedido regresa a la bandeja de análisis para poder cotizarse de nuevo
    # (QuoteService.reject_quote/expire_quote hacen esta transición).
    OrderStatus.QUOTED: [OrderStatus.APPROVED, OrderStatus.CANCELLED, OrderStatus.RECEIVED],
    OrderStatus.APPROVED: [OrderStatus.PENDING_DEPOSIT, OrderStatus.FULLY_PAID, OrderStatus.CANCELLED],
    OrderStatus.PENDING_DEPOSIT: [OrderStatus.DEPOSIT_PAID, OrderStatus.CANCELLED],
    OrderStatus.DEPOSIT_PAID: [OrderStatus.PRINTING],
    OrderStatus.PRINTING: [OrderStatus.POST_PROCESSING],
    OrderStatus.POST_PROCESSING: [OrderStatus.READY],
    OrderStatus.READY: [OrderStatus.PENDING_BALANCE, OrderStatus.FULLY_PAID, OrderStatus.DELIVERED],
    OrderStatus.PENDING_BALANCE: [OrderStatus.FULLY_PAID],
    OrderStatus.FULLY_PAID: [OrderStatus.PRINTING, OrderStatus.DELIVERED],
    OrderStatus.DELIVERED: [],
    OrderStatus.CANCELLED: [],
}

# Estados desde los que se puede cancelar
CANCELLABLE_STATUSES: set[str] = {
    OrderStatus.RECEIVED,
    OrderStatus.PENDING_ANALYSIS,
    OrderStatus.QUOTED,
    OrderStatus.APPROVED,
    OrderStatus.PENDING_DEPOSIT,
}


class OrderStatusTransitionService:
    @staticmethod
    @transaction.atomic
    def transition(order: Order, new_status: str, changed_by, notes: str = "") -> Order:
        """
        Realiza una transición de estado válida.
        Valida la transición, actualiza el pedido, y genera registros de auditoría.
        """
        # Se vuelve a leer el pedido con bloqueo de fila: dos cambios de
        # estado simultáneos sobre el mismo pedido no deben poder validar
        # ambos contra el mismo current_status y crear historiales
        # contradictorios.
        order = Order.objects.select_for_update().get(pk=order.pk)

        current_status = order.status
        allowed = VALID_TRANSITIONS.get(current_status, [])

        if new_status not in allowed:
            raise ValueError(f"Transición inválida: {current_status} → {new_status}.")

        # READY → DELIVERED solo si el pedido ya está completamente pagado
        if new_status == OrderStatus.DELIVERED:
            if order.payment_status != OrderPaymentStatus.FULLY_PAID:
                raise ValueError("No se puede marcar como DELIVERED: el pedido no está completamente pagado.")

        # DEPOSIT_PAID/FULLY_PAID → PRINTING solo si el pago realmente está
        # confirmado — antes solo se validaba para DELIVERED, así que un
        # pedido podía "empezar a imprimirse" con el anticipo pendiente.
        if new_status == OrderStatus.PRINTING:
            if order.payment_status not in (OrderPaymentStatus.DEPOSIT_PAID, OrderPaymentStatus.FULLY_PAID):
                raise ValueError("No se puede pasar a PRINTING: el pago no está confirmado.")

        previous_status = order.status
        order.status = new_status
        now = timezone.now()

        update_fields = ["status", "updated_at"]

        if new_status == OrderStatus.APPROVED:
            order.approved_at = now
            update_fields.append("approved_at")
        elif new_status == OrderStatus.READY:
            order.ready_at = now
            update_fields.append("ready_at")
        elif new_status == OrderStatus.DELIVERED:
            order.delivered_at = now
            update_fields.append("delivered_at")

        order.save(update_fields=update_fields)

        ProductionHistory.objects.create(
            order=order,
            previous_status=previous_status,
            new_status=new_status,
            changed_by=changed_by,
            notes=notes,
        )

        OrderEvent.objects.create(
            order=order,
            event_type=EventType.STATUS_CHANGED,
            event_description=f"Estado cambiado de {previous_status} a {new_status}.",
            metadata={
                "previous_status": previous_status,
                "new_status": new_status,
                "notes": notes,
            },
            created_by=changed_by,
        )

        _send_status_notification(order, new_status)

        return order

    @staticmethod
    @transaction.atomic
    def cancel_order(order: Order, cancelled_by, reason: str) -> Order:
        """
        Cancela un pedido.
        Solo permitido desde: RECEIVED, PENDING_ANALYSIS, QUOTED, APPROVED, PENDING_DEPOSIT.
        Fuente oficial: docs/appendices/status-flow.md — sección Cancelaciones.
        """
        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.status not in CANCELLABLE_STATUSES:
            raise ValueError(f"No se puede cancelar un pedido en estado {order.status}.")

        previous_status = order.status
        now = timezone.now()

        order.status = OrderStatus.CANCELLED
        order.cancelled_at = now
        order.cancellation_reason = reason
        order.save(update_fields=["status", "cancelled_at", "cancellation_reason", "updated_at"])

        ProductionHistory.objects.create(
            order=order,
            previous_status=previous_status,
            new_status=OrderStatus.CANCELLED,
            changed_by=cancelled_by,
            notes=reason,
        )

        OrderEvent.objects.create(
            order=order,
            event_type=EventType.ORDER_CANCELLED,
            event_description=f"Pedido cancelado. Razón: {reason}",
            metadata={"previous_status": previous_status, "reason": reason},
            created_by=cancelled_by,
        )

        transaction.on_commit(lambda: NotificationService.notify_order_cancelled(order))

        return order


    @staticmethod
    @transaction.atomic
    def revert_status(order: Order, reverted_by, reason: str) -> Order:
        """
        Revierte el pedido al estado anterior (según ProductionHistory).
        Solo admin. No permite revertir DELIVERED ni CANCELLED.
        """
        order = Order.objects.select_for_update().get(pk=order.pk)
        NON_REVERTIBLE = {OrderStatus.DELIVERED, OrderStatus.CANCELLED}
        if order.status in NON_REVERTIBLE:
            raise ValueError(f"No se puede revertir un pedido en estado {order.status}.")

        last_entry = (
            ProductionHistory.objects.filter(order=order).order_by("-changed_at").first()
        )
        if not last_entry:
            raise ValueError("No hay historial de estados para revertir.")

        target_status = last_entry.previous_status

        previous_status = order.status
        order.status = target_status
        update_fields = ["status", "updated_at"]

        if previous_status == OrderStatus.APPROVED:
            order.approved_at = None
            update_fields.append("approved_at")
        elif previous_status == OrderStatus.READY:
            order.ready_at = None
            update_fields.append("ready_at")

        order.save(update_fields=update_fields)

        ProductionHistory.objects.create(
            order=order,
            previous_status=previous_status,
            new_status=target_status,
            changed_by=reverted_by,
            notes=f"[REVERSIÓN] {reason}",
        )

        OrderEvent.objects.create(
            order=order,
            event_type=EventType.STATUS_CHANGED,
            event_description=f"Estado revertido de {previous_status} a {target_status}. Razón: {reason}",
            metadata={
                "previous_status": previous_status,
                "new_status": target_status,
                "reverted": True,
                "reason": reason,
            },
            created_by=reverted_by,
        )

        return order


def _send_status_notification(order: Order, new_status: str) -> None:
    """Envía notificación al cliente según el nuevo estado del pedido."""
    if new_status == OrderStatus.PRINTING:
        transaction.on_commit(lambda: NotificationService.notify_order_in_production(order))
    elif new_status == OrderStatus.READY:
        from apps.orders.models import OrderPaymentStatus

        if order.payment_status == OrderPaymentStatus.DEPOSIT_PAID:
            transaction.on_commit(lambda: NotificationService.notify_balance_pending(order))
        else:
            transaction.on_commit(lambda: NotificationService.notify_order_ready(order))
    elif new_status == OrderStatus.DELIVERED:
        transaction.on_commit(lambda: NotificationService.notify_order_delivered(order))
