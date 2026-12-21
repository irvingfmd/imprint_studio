"""
Tests de servicios de la app production.
Casos del plan: 43 (PRINTING), 44 (POST_PROCESSING), 45 (READY),
                46 (DELIVERED), 47 (historial), 52-57 (eventos de estado).

Cubre la matriz completa de VALID_TRANSITIONS de OrderStatusTransitionService
y las reglas especiales del status-flow.md.
"""

import pytest

from apps.orders.models import (
    EventType,
    Order,
    OrderEvent,
    OrderPaymentStatus,
    OrderStatus,
    RequestType,
)
from apps.production.models import ProductionHistory
from apps.production.services import OrderStatusTransitionService


def _make_order(customer, status=OrderStatus.RECEIVED, payment_status=OrderPaymentStatus.NO_PAYMENT) -> Order:
    order = Order.objects.create(
        customer=customer,
        request_type=RequestType.REFERENCE,
        title="Pedido Producción",
        description="Test de transiciones",
        quantity=1,
        priority="NORMAL",
        status=status,
    )
    if payment_status != OrderPaymentStatus.NO_PAYMENT:
        order.payment_status = payment_status
        order.save(update_fields=["payment_status", "updated_at"])
    return order


# --- Transiciones válidas individuales ---


@pytest.mark.django_db
class TestValidTransitions:
    def test_received_to_quoted(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.RECEIVED)
        OrderStatusTransitionService.transition(order, OrderStatus.QUOTED, admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.QUOTED

    def test_pending_analysis_to_quoted(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.PENDING_ANALYSIS)
        OrderStatusTransitionService.transition(order, OrderStatus.QUOTED, admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.QUOTED

    def test_quoted_to_approved_saves_approved_at(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.QUOTED)
        OrderStatusTransitionService.transition(order, OrderStatus.APPROVED, admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.APPROVED
        assert order.approved_at is not None

    def test_approved_to_pending_deposit(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.APPROVED)
        OrderStatusTransitionService.transition(order, OrderStatus.PENDING_DEPOSIT, admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.PENDING_DEPOSIT

    def test_approved_to_fully_paid(self, customer, admin_user):
        # Flujo pago completo: APPROVED → FULLY_PAID
        order = _make_order(customer, status=OrderStatus.APPROVED)
        OrderStatusTransitionService.transition(order, OrderStatus.FULLY_PAID, admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.FULLY_PAID

    def test_pending_deposit_to_deposit_paid(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.PENDING_DEPOSIT)
        OrderStatusTransitionService.transition(order, OrderStatus.DEPOSIT_PAID, admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.DEPOSIT_PAID

    def test_deposit_paid_to_printing(self, customer, admin_user):
        """Caso 43: PRINTING."""
        order = _make_order(customer, status=OrderStatus.DEPOSIT_PAID, payment_status=OrderPaymentStatus.DEPOSIT_PAID)
        OrderStatusTransitionService.transition(order, OrderStatus.PRINTING, admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.PRINTING

    def test_printing_to_post_processing(self, customer, admin_user):
        """Caso 44: POST_PROCESSING."""
        order = _make_order(customer, status=OrderStatus.PRINTING)
        OrderStatusTransitionService.transition(order, OrderStatus.POST_PROCESSING, admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.POST_PROCESSING

    def test_post_processing_to_ready_saves_ready_at(self, customer, admin_user):
        """Caso 45: READY."""
        order = _make_order(customer, status=OrderStatus.POST_PROCESSING)
        OrderStatusTransitionService.transition(order, OrderStatus.READY, admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.READY
        assert order.ready_at is not None

    def test_ready_to_pending_balance(self, customer, admin_user):
        order = _make_order(
            customer,
            status=OrderStatus.READY,
            payment_status=OrderPaymentStatus.DEPOSIT_PAID,
        )
        OrderStatusTransitionService.transition(order, OrderStatus.PENDING_BALANCE, admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.PENDING_BALANCE

    def test_pending_balance_to_fully_paid(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.PENDING_BALANCE)
        OrderStatusTransitionService.transition(order, OrderStatus.FULLY_PAID, admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.FULLY_PAID

    def test_fully_paid_to_printing_full_payment_flow(self, customer, admin_user):
        """Flujo pago completo (100%): FULLY_PAID → PRINTING → ... → DELIVERED."""
        order = _make_order(
            customer,
            status=OrderStatus.FULLY_PAID,
            payment_status=OrderPaymentStatus.FULLY_PAID,
        )
        OrderStatusTransitionService.transition(order, OrderStatus.PRINTING, admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.PRINTING

    def test_fully_paid_to_delivered_saves_delivered_at(self, customer, admin_user):
        """Caso 46: DELIVERED — requiere payment_status = FULLY_PAID."""
        order = _make_order(
            customer,
            status=OrderStatus.FULLY_PAID,
            payment_status=OrderPaymentStatus.FULLY_PAID,
        )
        OrderStatusTransitionService.transition(order, OrderStatus.DELIVERED, admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.DELIVERED
        assert order.delivered_at is not None

    def test_quinto_pedido_entregado_genera_codigo_de_lealtad(
        self, customer, admin_user, django_capture_on_commit_callbacks
    ):
        from apps.loyalty.models import DiscountCode
        from apps.loyalty.services import LOYALTY_DELIVERED_ORDERS_PER_REWARD

        for _ in range(LOYALTY_DELIVERED_ORDERS_PER_REWARD - 1):
            Order.objects.create(
                customer=customer,
                request_type=RequestType.REFERENCE,
                title="Pedido previo",
                description="Test",
                quantity=1,
                priority="NORMAL",
                status=OrderStatus.DELIVERED,
            )

        order = _make_order(
            customer,
            status=OrderStatus.FULLY_PAID,
            payment_status=OrderPaymentStatus.FULLY_PAID,
        )
        with django_capture_on_commit_callbacks(execute=True):
            OrderStatusTransitionService.transition(order, OrderStatus.DELIVERED, admin_user)

        assert DiscountCode.objects.filter(customer=customer).exists()


# --- Registros de auditoría ---


@pytest.mark.django_db
class TestTransitionAuditRecords:
    def test_creates_production_history(self, customer, admin_user):
        """Caso 47: registro en production_history."""
        order = _make_order(customer, status=OrderStatus.DEPOSIT_PAID, payment_status=OrderPaymentStatus.DEPOSIT_PAID)
        OrderStatusTransitionService.transition(order, OrderStatus.PRINTING, admin_user)
        history = ProductionHistory.objects.filter(order=order, new_status=OrderStatus.PRINTING)
        assert history.exists()

    def test_history_stores_previous_status(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.RECEIVED)
        OrderStatusTransitionService.transition(order, OrderStatus.QUOTED, admin_user)
        history = ProductionHistory.objects.get(order=order, new_status=OrderStatus.QUOTED)
        assert history.previous_status == OrderStatus.RECEIVED

    def test_history_stores_changed_by(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.RECEIVED)
        OrderStatusTransitionService.transition(order, OrderStatus.QUOTED, admin_user)
        history = ProductionHistory.objects.get(order=order, new_status=OrderStatus.QUOTED)
        assert history.changed_by == admin_user

    def test_history_stores_notes(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.RECEIVED)
        OrderStatusTransitionService.transition(order, OrderStatus.QUOTED, admin_user, notes="Revisado")
        history = ProductionHistory.objects.get(order=order, new_status=OrderStatus.QUOTED)
        assert history.notes == "Revisado"

    def test_creates_status_changed_event(self, customer, admin_user):
        """Caso 52+: evento STATUS_CHANGED generado."""
        order = _make_order(customer, status=OrderStatus.PRINTING)
        OrderStatusTransitionService.transition(order, OrderStatus.POST_PROCESSING, admin_user)
        assert OrderEvent.objects.filter(
            order=order,
            event_type=EventType.STATUS_CHANGED,
        ).exists()

    def test_event_contains_previous_and_new_status(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.RECEIVED)
        OrderStatusTransitionService.transition(order, OrderStatus.QUOTED, admin_user)
        event = OrderEvent.objects.filter(
            order=order,
            event_type=EventType.STATUS_CHANGED,
        ).latest("created_at")
        assert event.metadata["previous_status"] == OrderStatus.RECEIVED
        assert event.metadata["new_status"] == OrderStatus.QUOTED


# --- Transiciones inválidas ---


@pytest.mark.django_db
class TestInvalidTransitions:
    def test_received_to_printing_raises_error(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.RECEIVED)
        with pytest.raises(ValueError, match="Transición inválida"):
            OrderStatusTransitionService.transition(order, OrderStatus.PRINTING, admin_user)

    def test_quoted_to_pending_deposit_without_approved_raises_error(self, customer, admin_user):
        # QUOTED → PENDING_DEPOSIT está prohibido; debe pasar por APPROVED
        order = _make_order(customer, status=OrderStatus.QUOTED)
        with pytest.raises(ValueError, match="Transición inválida"):
            OrderStatusTransitionService.transition(order, OrderStatus.PENDING_DEPOSIT, admin_user)

    def test_delivered_to_any_state_raises_error(self, customer, admin_user):
        # DELIVERED es estado final
        order = _make_order(
            customer,
            status=OrderStatus.DELIVERED,
            payment_status=OrderPaymentStatus.FULLY_PAID,
        )
        with pytest.raises(ValueError, match="Transición inválida"):
            OrderStatusTransitionService.transition(order, OrderStatus.PRINTING, admin_user)

    def test_cancelled_to_any_state_raises_error(self, customer, admin_user):
        # CANCELLED es estado final
        order = _make_order(customer, status=OrderStatus.CANCELLED)
        with pytest.raises(ValueError, match="Transición inválida"):
            OrderStatusTransitionService.transition(order, OrderStatus.RECEIVED, admin_user)

    def test_ready_to_delivered_without_full_payment_raises_error(self, customer, admin_user):
        # READY → DELIVERED solo si payment_status = FULLY_PAID
        order = _make_order(
            customer,
            status=OrderStatus.READY,
            payment_status=OrderPaymentStatus.DEPOSIT_PAID,
        )
        with pytest.raises(ValueError, match="completamente pagado"):
            OrderStatusTransitionService.transition(order, OrderStatus.DELIVERED, admin_user)

    def test_deposit_paid_to_delivered_raises_error(self, customer, admin_user):
        order = _make_order(
            customer,
            status=OrderStatus.DEPOSIT_PAID,
            payment_status=OrderPaymentStatus.FULLY_PAID,
        )
        with pytest.raises(ValueError, match="Transición inválida"):
            OrderStatusTransitionService.transition(order, OrderStatus.DELIVERED, admin_user)

    def test_printing_to_fully_paid_raises_error(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.PRINTING)
        with pytest.raises(ValueError, match="Transición inválida"):
            OrderStatusTransitionService.transition(order, OrderStatus.FULLY_PAID, admin_user)


# --- Cancelaciones ---


@pytest.mark.django_db
class TestCancelOrder:
    def test_cancels_from_received(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.RECEIVED)
        OrderStatusTransitionService.cancel_order(order, admin_user, reason="Desistió")
        order.refresh_from_db()
        assert order.status == OrderStatus.CANCELLED

    def test_cancels_from_pending_analysis(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.PENDING_ANALYSIS)
        OrderStatusTransitionService.cancel_order(order, admin_user, reason="STL inválido")
        order.refresh_from_db()
        assert order.status == OrderStatus.CANCELLED

    def test_cancels_from_quoted(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.QUOTED)
        OrderStatusTransitionService.cancel_order(order, admin_user, reason="Sin respuesta")
        order.refresh_from_db()
        assert order.status == OrderStatus.CANCELLED

    def test_cancels_from_approved(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.APPROVED)
        OrderStatusTransitionService.cancel_order(order, admin_user, reason="Cliente canceló")
        order.refresh_from_db()
        assert order.status == OrderStatus.CANCELLED

    def test_cancels_from_pending_deposit(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.PENDING_DEPOSIT)
        OrderStatusTransitionService.cancel_order(order, admin_user, reason="Vencimiento de plazo")
        order.refresh_from_db()
        assert order.status == OrderStatus.CANCELLED

    def test_does_not_cancel_from_deposit_paid(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.DEPOSIT_PAID)
        with pytest.raises(ValueError, match="No se puede cancelar"):
            OrderStatusTransitionService.cancel_order(order, admin_user, reason="x")

    def test_does_not_cancel_from_printing(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.PRINTING)
        with pytest.raises(ValueError, match="No se puede cancelar"):
            OrderStatusTransitionService.cancel_order(order, admin_user, reason="x")

    def test_does_not_cancel_from_delivered(self, customer, admin_user):
        order = _make_order(
            customer,
            status=OrderStatus.DELIVERED,
            payment_status=OrderPaymentStatus.FULLY_PAID,
        )
        with pytest.raises(ValueError, match="No se puede cancelar"):
            OrderStatusTransitionService.cancel_order(order, admin_user, reason="x")

    def test_saves_cancelled_at(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.RECEIVED)
        OrderStatusTransitionService.cancel_order(order, admin_user, reason="Razón")
        order.refresh_from_db()
        assert order.cancelled_at is not None

    def test_saves_cancellation_reason(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.RECEIVED)
        OrderStatusTransitionService.cancel_order(order, admin_user, reason="Cliente cambió de opinión")
        order.refresh_from_db()
        assert order.cancellation_reason == "Cliente cambió de opinión"

    def test_creates_production_history(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.QUOTED)
        OrderStatusTransitionService.cancel_order(order, admin_user, reason="Cancelado")
        assert ProductionHistory.objects.filter(
            order=order,
            new_status=OrderStatus.CANCELLED,
        ).exists()

    def test_creates_order_cancelled_event(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.QUOTED)
        OrderStatusTransitionService.cancel_order(order, admin_user, reason="Cancelado")
        assert OrderEvent.objects.filter(
            order=order,
            event_type=EventType.ORDER_CANCELLED,
        ).exists()


# --- Fecha de entrega estimada ---


def test_delivery_business_days_add_drying_for_premium_and_painted() -> None:
    from apps.production.services import delivery_business_days

    assert delivery_business_days("NORMAL", 0) == (5, 7)
    assert delivery_business_days("URGENT", 3) == (3, 4)
    assert delivery_business_days("EXPRESS", 4) == (3, 4)


@pytest.mark.django_db
def test_add_business_days_skips_weekends_and_holidays() -> None:
    from datetime import date

    from apps.configuration.models import Holiday
    from apps.production.services import add_business_days

    friday = date(2026, 11, 20)
    assert add_business_days(friday, 1) == date(2026, 11, 23)  # salta sábado y domingo
    Holiday.objects.create(holiday_date=date(2026, 11, 23), holiday_name="Revolución")
    assert add_business_days(friday, 1) == date(2026, 11, 24)  # y el festivo


@pytest.mark.django_db
def test_deposit_paid_sets_estimated_delivery_date_once(customer, admin_user) -> None:
    from apps.production.services import add_business_days
    from django.utils import timezone

    order = _make_order(customer, status=OrderStatus.PENDING_DEPOSIT)
    order = OrderStatusTransitionService.transition(order, OrderStatus.DEPOSIT_PAID, admin_user)
    order.refresh_from_db()
    assert order.estimated_delivery_date == add_business_days(timezone.localdate(), 7)  # NORMAL, sin acabado


def test_delivery_short_job_keeps_priority_range() -> None:
    from decimal import Decimal

    from apps.production.services import delivery_business_days

    # 3 h × 1.2 = 3.6 h → 1 día de impresión: manda el rango Normal 5–7
    assert delivery_business_days("NORMAL", 0, Decimal("3"), Decimal("20")) == (5, 7)


def test_delivery_long_job_extends_by_print_days_and_contingency() -> None:
    from decimal import Decimal

    from apps.production.services import delivery_business_days

    # 80 h × 1.2 = 96 h ÷ 12 h/día = 8 días; imprevistos 1 + 8 // 3 = 3 → (8, 11)
    assert delivery_business_days("NORMAL", 0, Decimal("80"), Decimal("20")) == (8, 11)
    # Urgente con 30 h: 36 h → 3 días + 2 de imprevistos; pintado +2 de secado
    assert delivery_business_days("URGENT", 4, Decimal("30"), Decimal("20")) == (5, 7)
