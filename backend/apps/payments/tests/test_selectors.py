"""
Tests de selectores de la app payments.
Cubre: get_payment_by_id, get_payments_for_order,
       get_pending_payments, get_all_payments.
Verifica aislamiento y filtros.
"""

from decimal import Decimal

import pytest

from apps.orders.models import Order, OrderStatus, RequestType
from apps.payments import selectors
from apps.payments.models import (
    Payment,
    PaymentMethod,
    PaymentStatus,
    PaymentType,
)


def _make_order(customer) -> Order:
    return Order.objects.create(
        customer=customer,
        request_type=RequestType.REFERENCE,
        title="Pedido Selector",
        description="Test",
        quantity=1,
        priority="NORMAL",
        status=OrderStatus.RECEIVED,
    )


def _make_payment(order, status=PaymentStatus.PENDING, ptype=PaymentType.DEPOSIT, is_deleted=False) -> Payment:
    return Payment.objects.create(
        order=order,
        amount=Decimal("218.24"),
        payment_type=ptype,
        payment_method=PaymentMethod.BANK_TRANSFER,
        payment_status=status,
        is_deleted=is_deleted,
    )






@pytest.mark.django_db
class TestGetOtherPendingPaymentsForCustomer:
    def test_retorna_pago_pendiente_de_otro_pedido_del_mismo_cliente(self, customer):
        order1 = _make_order(customer)
        order2 = _make_order(customer)
        payment2 = _make_payment(order2)
        results = list(
            selectors.get_other_pending_payments_for_customer(str(customer.id), exclude_order_id=str(order1.id))
        )
        assert results == [payment2]

    def test_excluye_el_pedido_actual(self, customer):
        order1 = _make_order(customer)
        _make_payment(order1)
        results = list(
            selectors.get_other_pending_payments_for_customer(str(customer.id), exclude_order_id=str(order1.id))
        )
        assert results == []

    def test_excluye_pagos_no_pendientes(self, customer):
        order1 = _make_order(customer)
        order2 = _make_order(customer)
        _make_payment(order2, status=PaymentStatus.CONFIRMED)
        results = list(
            selectors.get_other_pending_payments_for_customer(str(customer.id), exclude_order_id=str(order1.id))
        )
        assert results == []

    def test_excluye_pedidos_de_otro_cliente(self, customer, admin_user):
        order1 = _make_order(customer)
        other_order = _make_order(admin_user)
        _make_payment(other_order)
        results = list(
            selectors.get_other_pending_payments_for_customer(str(customer.id), exclude_order_id=str(order1.id))
        )
        assert results == []

    def test_excluye_pagos_eliminados(self, customer):
        order1 = _make_order(customer)
        order2 = _make_order(customer)
        _make_payment(order2, is_deleted=True)
        results = list(
            selectors.get_other_pending_payments_for_customer(str(customer.id), exclude_order_id=str(order1.id))
        )
        assert results == []




@pytest.mark.django_db
class TestGetAllPayments:
    def test_returns_all_without_filters(self, customer):
        order = _make_order(customer)
        _make_payment(order, status=PaymentStatus.PENDING)
        _make_payment(order, status=PaymentStatus.CONFIRMED, ptype=PaymentType.FULL_PAYMENT)
        qs = selectors.get_all_payments()
        assert qs.count() == 2

    def test_filters_by_payment_type(self, customer):
        order = _make_order(customer)
        _make_payment(order, ptype=PaymentType.DEPOSIT)
        _make_payment(order, ptype=PaymentType.FULL_PAYMENT)
        qs = selectors.get_all_payments(payment_type=PaymentType.DEPOSIT)
        assert qs.count() == 1

    def test_filters_by_payment_status(self, customer):
        order = _make_order(customer)
        _make_payment(order, status=PaymentStatus.PENDING)
        _make_payment(order, status=PaymentStatus.CONFIRMED)
        qs = selectors.get_all_payments(payment_status=PaymentStatus.CONFIRMED)
        assert qs.count() == 1

    def test_filters_by_order_id(self, customer):
        order1 = _make_order(customer)
        order2 = _make_order(customer)
        _make_payment(order1)
        _make_payment(order2)
        qs = selectors.get_all_payments(order_id=str(order1.id))
        assert qs.count() == 1

    def test_excludes_deleted(self, customer):
        order = _make_order(customer)
        _make_payment(order, is_deleted=True)
        qs = selectors.get_all_payments()
        assert qs.count() == 0
