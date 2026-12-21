"""
Tests de los endpoints de la app shipping.

Endpoints cubiertos:
  GET/POST /api/v1/shipping-addresses/
  GET/PUT/DELETE /api/v1/shipping-addresses/{address_id}/
  GET /api/v1/shipments/{shipment_id}/
  POST /api/v1/admin/orders/{order_id}/shipment/
  PUT /api/v1/admin/shipments/{shipment_id}/delivered/
"""

from decimal import Decimal

import pytest

from apps.orders.models import Order, OrderPaymentStatus, OrderStatus, RequestType
from apps.shipping.models import Shipment, ShippingAddress

# --- URL helpers ---


def addresses_url():
    return "/api/v1/shipping-addresses/"


def address_detail_url(address_id):
    return f"/api/v1/shipping-addresses/{address_id}/"


def shipment_url(shipment_id):
    return f"/api/v1/shipments/{shipment_id}/"


def admin_create_shipment_url(order_id):
    return f"/api/v1/admin/orders/{order_id}/shipment/"


def admin_set_shipping_address_url(order_id):
    return f"/api/v1/admin/orders/{order_id}/shipping-address/"


def admin_delivered_url(shipment_id):
    return f"/api/v1/admin/shipments/{shipment_id}/delivered/"


# --- Helpers de datos ---


def _valid_address_data(**kwargs) -> dict:
    base = {
        "address_name": "Casa",
        "street": "Av. Central",
        "external_number": "100",
        "neighborhood": "Centro",
        "postal_code": "29000",
        "city": "Tuxtla Gutiérrez",
        "state": "Chiapas",
    }
    base.update(kwargs)
    return base


def _make_address(user, is_default=False) -> ShippingAddress:
    return ShippingAddress.objects.create(
        user=user,
        address_name="Casa",
        street="Calle 1",
        external_number="1",
        neighborhood="Centro",
        postal_code="29000",
        city="Tuxtla",
        state="Chiapas",
        is_default=is_default,
    )


def _make_order(customer, status=OrderStatus.RECEIVED, payment_status=None) -> Order:
    order = Order.objects.create(
        customer=customer,
        request_type=RequestType.REFERENCE,
        title="Pedido Envío",
        description="Test",
        quantity=1,
        priority="NORMAL",
        status=status,
    )
    if payment_status:
        order.payment_status = payment_status
        order.save(update_fields=["payment_status", "updated_at"])
    return order


# --- GET/POST /api/v1/shipping-addresses/ ---




# --- GET/PUT/DELETE /api/v1/shipping-addresses/{address_id}/ ---




# --- GET /api/v1/shipments/{shipment_id}/ ---




# --- POST /api/v1/admin/orders/{order_id}/shipment/ ---


@pytest.mark.django_db
class TestAdminCreateShipmentView:
    def test_sin_token_devuelve_401(self, api_client, customer):
        order = _make_order(customer)
        resp = api_client.post(admin_create_shipment_url(order.id), {})
        assert resp.status_code == 401

    def test_cliente_devuelve_403(self, auth_client, customer):
        order = _make_order(customer)
        resp = auth_client.post(admin_create_shipment_url(order.id), {}, format="json")
        assert resp.status_code == 403

    def test_pedido_inexistente_devuelve_404(self, admin_client):
        import uuid

        resp = admin_client.post(
            admin_create_shipment_url(uuid.uuid4()),
            {"carrier_name": "DHL"},
            format="json",
        )
        assert resp.status_code == 404

    def test_admin_crea_shipment_exitosamente(self, admin_client, customer):
        order = _make_order(customer)
        resp = admin_client.post(
            admin_create_shipment_url(order.id),
            {
                "carrier_name": "DHL",
                "tracking_number": "9876543210",
                "shipping_cost": "50.00",
            },
            format="json",
        )
        assert resp.status_code == 201
        assert Shipment.objects.filter(order=order).exists()

    def test_shipment_duplicado_devuelve_400(self, admin_client, customer):
        order = _make_order(customer)
        Shipment.objects.create(order=order)
        resp = admin_client.post(
            admin_create_shipment_url(order.id),
            {"carrier_name": "DHL"},
            format="json",
        )
        assert resp.status_code == 400

    def test_todos_los_campos_son_opcionales(self, admin_client, customer):
        order = _make_order(customer)
        resp = admin_client.post(admin_create_shipment_url(order.id), {}, format="json")
        assert resp.status_code == 201


# --- POST /api/v1/admin/orders/{order_id}/shipping-address/ ---


@pytest.mark.django_db
class TestAdminSetShippingAddressView:
    def test_sin_token_devuelve_401(self, api_client, customer):
        order = _make_order(customer)
        resp = api_client.post(admin_set_shipping_address_url(order.id), {})
        assert resp.status_code == 401

    def test_cliente_devuelve_403(self, auth_client, customer):
        order = _make_order(customer)
        resp = auth_client.post(admin_set_shipping_address_url(order.id), _valid_address_data(), format="json")
        assert resp.status_code == 403

    def test_pedido_inexistente_devuelve_404(self, admin_client):
        import uuid

        resp = admin_client.post(admin_set_shipping_address_url(uuid.uuid4()), _valid_address_data(), format="json")
        assert resp.status_code == 404

    def test_admin_crea_y_asigna_direccion_al_cliente_dueno(self, admin_client, customer):
        order = _make_order(customer)
        resp = admin_client.post(admin_set_shipping_address_url(order.id), _valid_address_data(), format="json")
        assert resp.status_code == 201

        address = ShippingAddress.objects.get(id=resp.data["data"]["id"])
        assert address.user_id == customer.id

        order.refresh_from_db()
        assert order.shipping_address_id == address.id

    def test_campos_faltantes_devuelve_400(self, admin_client, customer):
        order = _make_order(customer)
        resp = admin_client.post(admin_set_shipping_address_url(order.id), {"address_name": "Casa"}, format="json")
        assert resp.status_code == 400


# --- PUT /api/v1/admin/shipments/{shipment_id}/delivered/ ---


@pytest.mark.django_db
class TestAdminMarkShipmentDeliveredView:
    def _setup(self, customer, admin_user):
        from apps.shipping.services import ShipmentService

        order = _make_order(
            customer,
            status=OrderStatus.FULLY_PAID,
            payment_status=OrderPaymentStatus.FULLY_PAID,
        )
        shipment = ShipmentService.create_shipment(
            order=order,
            carrier_name="DHL",
            tracking_number="123",
            shipping_cost=Decimal("0"),
            shipping_notes="",
            created_by=admin_user,
        )
        return order, shipment

    def test_sin_token_devuelve_401(self, api_client, customer, admin_user):
        _, shipment = self._setup(customer, admin_user)
        resp = api_client.put(admin_delivered_url(shipment.id))
        assert resp.status_code == 401

    def test_cliente_devuelve_403(self, auth_client, customer, admin_user):
        _, shipment = self._setup(customer, admin_user)
        resp = auth_client.put(admin_delivered_url(shipment.id), {}, format="json")
        assert resp.status_code == 403

    def test_shipment_inexistente_devuelve_404(self, admin_client):
        import uuid

        resp = admin_client.put(admin_delivered_url(uuid.uuid4()), {}, format="json")
        assert resp.status_code == 404

    def test_admin_marca_entregado_exitosamente(self, admin_client, customer, admin_user):
        _, shipment = self._setup(customer, admin_user)
        resp = admin_client.put(admin_delivered_url(shipment.id), {}, format="json")
        assert resp.status_code == 200
        shipment.refresh_from_db()
        assert shipment.delivered_at is not None

    def test_ya_entregado_devuelve_400(self, admin_client, customer, admin_user):
        _, shipment = self._setup(customer, admin_user)
        admin_client.put(admin_delivered_url(shipment.id), {}, format="json")
        shipment.refresh_from_db()
        resp = admin_client.put(admin_delivered_url(shipment.id), {}, format="json")
        assert resp.status_code == 400
