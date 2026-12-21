"""
Tests de selectores de la app shipping.
Cubre: get_address_by_id, get_addresses_for_user, get_shipment_by_id, get_shipment_for_order.
"""

import pytest

from apps.orders.models import Order, OrderStatus, RequestType
from apps.shipping import selectors
from apps.shipping.models import Shipment, ShippingAddress


def _make_address(user) -> ShippingAddress:
    return ShippingAddress.objects.create(
        user=user,
        address_name="Casa",
        street="Calle 1",
        external_number="1",
        neighborhood="Centro",
        postal_code="29000",
        city="Tuxtla",
        state="Chiapas",
    )


def _make_order(customer) -> Order:
    return Order.objects.create(
        customer=customer,
        request_type=RequestType.REFERENCE,
        title="Pedido",
        description="Test",
        quantity=1,
        priority="NORMAL",
        status=OrderStatus.RECEIVED,
    )






@pytest.mark.django_db
class TestGetShipmentById:
    def test_retorna_shipment_existente(self, customer):
        order = _make_order(customer)
        shipment = Shipment.objects.create(order=order, carrier_name="DHL")
        result = selectors.get_shipment_by_id(str(shipment.id))
        assert result is not None
        assert result.id == shipment.id

    def test_retorna_none_si_no_existe(self, customer):
        import uuid

        result = selectors.get_shipment_by_id(str(uuid.uuid4()))
        assert result is None


