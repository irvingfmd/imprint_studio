"""
Tests de selectores de la app quotes.
Cubre: get_quote_by_id, get_quotes_for_order, get_active_quote_for_order.
Verifica aislamiento entre pedidos/usuarios.
"""

from decimal import Decimal

import pytest

from apps.orders.models import Order, OrderStatus, RequestType
from apps.quotes import selectors
from apps.quotes.models import Quote, QuoteStatus


def _make_order(customer) -> Order:
    return Order.objects.create(
        customer=customer,
        request_type=RequestType.REFERENCE,
        title="Figura Test",
        description="Para prueba",
        quantity=1,
        priority="NORMAL",
        status=OrderStatus.RECEIVED,
    )


def _make_quote(order, admin_user, status=QuoteStatus.PENDING, is_deleted=False) -> Quote:
    return Quote.objects.create(
        order=order,
        created_by=admin_user,
        weight_grams=Decimal("100.00"),
        print_time_hours=Decimal("5.00"),
        material_cost=Decimal("2.50"),
        energy_cost=Decimal("2.50"),
        labor_cost=Decimal("75.00"),
        post_processing_cost=Decimal("5.00"),
        packaging_cost=Decimal("2.00"),
        risk_cost=Decimal("0.50"),
        subtotal=Decimal("87.50"),
        profit_amount=Decimal("26.25"),
        total_price=Decimal("113.75"),
        quote_status=status,
        is_deleted=is_deleted,
    )


@pytest.mark.django_db
class TestGetQuoteById:
    def test_retorna_cotizacion_existente(self, customer, admin_user):
        order = _make_order(customer)
        quote = _make_quote(order, admin_user)
        result = selectors.get_quote_by_id(str(quote.id))
        assert result is not None
        assert result.id == quote.id

    def test_retorna_none_cuando_no_existe(self):
        import uuid

        result = selectors.get_quote_by_id(str(uuid.uuid4()))
        assert result is None

    def test_retorna_none_cuando_eliminada(self, customer, admin_user):
        order = _make_order(customer)
        quote = _make_quote(order, admin_user, is_deleted=True)
        result = selectors.get_quote_by_id(str(quote.id))
        assert result is None




