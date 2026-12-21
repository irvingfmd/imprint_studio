"""
Tests de los endpoints de la app payments.
Casos del plan: 32-42, 58, 60, 61.

Endpoints cubiertos:
  GET  /api/v1/orders/{order_id}/payments/
  GET  /api/v1/payments/{payment_id}/
  POST /api/v1/payments/{payment_id}/proof/
  GET  /api/v1/admin/payments/
  PUT  /api/v1/admin/payments/{payment_id}/confirm/
  PUT  /api/v1/admin/payments/{payment_id}/reject/
  POST /api/v1/admin/orders/{order_id}/payments/manual-confirmation/
  POST /api/v1/admin/orders/{order_id}/refund/
"""

from decimal import Decimal

import pytest

from apps.orders.models import Order, OrderStatus, RequestType
from apps.payments.models import (
    Payment,
    PaymentMethod,
    PaymentStatus,
    PaymentType,
)

# --- URL helpers ---


def order_payments_url(order_id):
    return f"/api/v1/orders/{order_id}/payments/"


def payment_url(payment_id):
    return f"/api/v1/payments/{payment_id}/"


def proof_url(payment_id):
    return f"/api/v1/payments/{payment_id}/proof/"


def admin_payments_url():
    return "/api/v1/admin/payments/"


def admin_confirm_url(payment_id):
    return f"/api/v1/admin/payments/{payment_id}/confirm/"


def admin_reject_url(payment_id):
    return f"/api/v1/admin/payments/{payment_id}/reject/"


def admin_manual_url(order_id):
    return f"/api/v1/admin/orders/{order_id}/payments/manual-confirmation/"


def admin_other_pending_url(order_id):
    return f"/api/v1/admin/orders/{order_id}/payments/other-pending/"


def admin_refund_url(order_id):
    return f"/api/v1/admin/orders/{order_id}/refund/"


# --- Helpers de datos ---


def _make_order(customer, status=OrderStatus.PENDING_DEPOSIT) -> Order:
    return Order.objects.create(
        customer=customer,
        request_type=RequestType.REFERENCE,
        title="Pedido Test",
        description="Para views",
        quantity=1,
        priority="NORMAL",
        status=status,
    )


def _make_payment(order, ptype=PaymentType.DEPOSIT, pstatus=PaymentStatus.PENDING) -> Payment:
    return Payment.objects.create(
        order=order,
        amount=Decimal("218.24"),
        payment_type=ptype,
        payment_method=PaymentMethod.BANK_TRANSFER,
        payment_status=pstatus,
    )


# --- Lista de pagos de un pedido ---




# --- Detalle de pago ---




# --- Subir comprobante ---




# --- Admin: lista de pagos ---


@pytest.mark.django_db
class TestAdminPaymentListView:
    def test_admin_sees_all_payments(self, admin_client, customer):
        order = _make_order(customer)
        _make_payment(order)
        _make_payment(order, pstatus=PaymentStatus.CONFIRMED)
        resp = admin_client.get(admin_payments_url())
        assert resp.status_code == 200
        assert resp.data["data"]["count"] >= 2

    def test_customer_at_admin_endpoint_returns_403(self, auth_client):
        # Caso 61
        resp = auth_client.get(admin_payments_url())
        assert resp.status_code == 403

    def test_unauthenticated_returns_401(self, api_client):
        # Caso 58
        resp = api_client.get(admin_payments_url())
        assert resp.status_code == 401

    def test_respuesta_incluye_num_pages(self, admin_client, customer):
        order = _make_order(customer)
        _make_payment(order)
        resp = admin_client.get(admin_payments_url())
        assert resp.status_code == 200
        assert "num_pages" in resp.data["data"]

    def test_page_size_limita_resultados(self, admin_client, customer):
        order = _make_order(customer)
        _make_payment(order)
        _make_payment(order)
        resp = admin_client.get(admin_payments_url() + "?page_size=1")
        assert resp.status_code == 200
        assert len(resp.data["data"]["results"]) == 1

    def test_page_size_invalido_devuelve_400(self, admin_client):
        resp = admin_client.get(admin_payments_url() + "?page_size=xyz")
        assert resp.status_code == 400

    def test_payment_status_filter(self, admin_client, customer):
        order = _make_order(customer)
        _make_payment(order, pstatus=PaymentStatus.PENDING)
        _make_payment(order, pstatus=PaymentStatus.CONFIRMED)
        resp = admin_client.get(admin_payments_url() + "?payment_status=PENDING")
        assert resp.status_code == 200
        assert resp.data["data"]["count"] == 1


# --- Admin: confirmar pago ---


@pytest.mark.django_db
class TestAdminConfirmPaymentView:
    def test_admin_confirms_payment(self, admin_client, customer):
        """Caso 33: confirmar anticipo."""
        order = _make_order(customer)
        payment = _make_payment(order, ptype=PaymentType.DEPOSIT)
        resp = admin_client.put(
            admin_confirm_url(payment.id),
            {"notes": "Verificado"},
            format="json",
        )
        assert resp.status_code == 200
        payment.refresh_from_db()
        assert payment.payment_status == PaymentStatus.CONFIRMED

    def test_customer_at_admin_endpoint_returns_403(self, auth_client, customer):
        # Caso 61
        order = _make_order(customer)
        payment = _make_payment(order)
        resp = auth_client.put(admin_confirm_url(payment.id), {}, format="json")
        assert resp.status_code == 403

    def test_unauthenticated_returns_401(self, api_client, customer):
        # Caso 58
        order = _make_order(customer)
        payment = _make_payment(order)
        resp = api_client.put(admin_confirm_url(payment.id), {})
        assert resp.status_code == 401

    def test_already_confirmed_payment_returns_400(self, admin_client, customer):
        order = _make_order(customer)
        payment = _make_payment(order, pstatus=PaymentStatus.CONFIRMED)
        resp = admin_client.put(admin_confirm_url(payment.id), {}, format="json")
        assert resp.status_code == 400


# --- Admin: rechazar pago ---


@pytest.mark.django_db
class TestAdminRejectPaymentView:
    def test_admin_rejects_payment(self, admin_client, customer):
        """Caso 36: pago rechazado."""
        order = _make_order(customer)
        payment = _make_payment(order)
        resp = admin_client.put(
            admin_reject_url(payment.id),
            {"reason": "Comprobante inválido"},
            format="json",
        )
        assert resp.status_code == 200
        payment.refresh_from_db()
        assert payment.payment_status == PaymentStatus.REJECTED

    def test_missing_reason_returns_400(self, admin_client, customer):
        order = _make_order(customer)
        payment = _make_payment(order)
        resp = admin_client.put(admin_reject_url(payment.id), {}, format="json")
        assert resp.status_code == 400

    def test_customer_at_admin_endpoint_returns_403(self, auth_client, customer):
        # Caso 61
        order = _make_order(customer)
        payment = _make_payment(order)
        resp = auth_client.put(
            admin_reject_url(payment.id),
            {"reason": "x"},
            format="json",
        )
        assert resp.status_code == 403

    def test_nonexistent_payment_returns_400(self, admin_client):
        import uuid

        resp = admin_client.put(
            admin_reject_url(uuid.uuid4()),
            {"reason": "Prueba"},
            format="json",
        )
        assert resp.status_code == 400


# --- Admin: confirmación manual ---


@pytest.mark.django_db
class TestAdminManualConfirmationView:
    def test_admin_registers_manual_payment(self, admin_client, customer):
        """Caso 35: confirmación manual."""
        order = _make_order(customer)
        resp = admin_client.post(
            admin_manual_url(order.id),
            {
                "payment_type": "DEPOSIT",
                "payment_method": "BANK_TRANSFER",
                "amount": "218.24",
                "notes": "Cliente envió foto por WhatsApp",
            },
            format="json",
        )
        assert resp.status_code == 201
        payment = Payment.objects.filter(order=order, manual_confirmation=True).first()
        assert payment is not None
        assert payment.payment_status == PaymentStatus.CONFIRMED

    def test_invalid_fields_return_400(self, admin_client, customer):
        order = _make_order(customer)
        resp = admin_client.post(
            admin_manual_url(order.id),
            {"payment_type": "DEPOSIT", "payment_method": "BANK_TRANSFER", "amount": "0.00"},
            format="json",
        )
        assert resp.status_code == 400

    def test_customer_at_admin_endpoint_returns_403(self, auth_client, customer):
        # Caso 61
        order = _make_order(customer)
        resp = auth_client.post(
            admin_manual_url(order.id),
            {"payment_type": "DEPOSIT", "payment_method": "CASH", "amount": "100.00"},
            format="json",
        )
        assert resp.status_code == 403

    def test_unauthenticated_returns_401(self, api_client, customer):
        # Caso 58
        order = _make_order(customer)
        resp = api_client.post(admin_manual_url(order.id), {})
        assert resp.status_code == 401


# --- Admin: otros pagos pendientes del mismo cliente ---


@pytest.mark.django_db
class TestAdminOtherPendingPaymentsView:
    def test_retorna_otro_pedido_pendiente_del_mismo_cliente(self, admin_client, customer):
        order1 = _make_order(customer)
        order2 = _make_order(customer)
        payment2 = _make_payment(order2)
        resp = admin_client.get(admin_other_pending_url(order1.id))
        assert resp.status_code == 200
        data = resp.data["data"]
        assert data["count"] == 1
        assert data["results"][0]["id"] == str(payment2.id)
        assert data["results"][0]["order_id"] == str(order2.id)

    def test_sin_otros_pedidos_pendientes_retorna_vacio(self, admin_client, customer):
        order1 = _make_order(customer)
        resp = admin_client.get(admin_other_pending_url(order1.id))
        assert resp.status_code == 200
        assert resp.data["data"]["count"] == 0

    def test_no_incluye_pedidos_de_otro_cliente(self, admin_client, customer, admin_user):
        order1 = _make_order(customer)
        other_order = _make_order(admin_user)
        _make_payment(other_order)
        resp = admin_client.get(admin_other_pending_url(order1.id))
        assert resp.status_code == 200
        assert resp.data["data"]["count"] == 0

    def test_pedido_inexistente_devuelve_404(self, admin_client):
        import uuid
        resp = admin_client.get(admin_other_pending_url(uuid.uuid4()))
        assert resp.status_code == 404

    def test_cliente_no_puede_usar_el_endpoint(self, auth_client, customer):
        order1 = _make_order(customer)
        resp = auth_client.get(admin_other_pending_url(order1.id))
        assert resp.status_code == 403


# --- Admin: reembolso ---


@pytest.mark.django_db
class TestAdminRefundView:
    def test_admin_registers_refund(self, admin_client, customer):
        """Casos 38-42: registrar reembolso."""
        order = _make_order(customer, status=OrderStatus.CANCELLED)
        _make_payment(order, ptype=PaymentType.DEPOSIT, pstatus=PaymentStatus.CONFIRMED)
        resp = admin_client.post(
            admin_refund_url(order.id),
            {"amount": "218.24", "reason": "Pedido cancelado antes de laminar"},
            format="json",
        )
        assert resp.status_code == 201
        payment = Payment.objects.filter(order=order, payment_type=PaymentType.REFUND).first()
        assert payment is not None

    def test_missing_reason_returns_400(self, admin_client, customer):
        order = _make_order(customer, status=OrderStatus.CANCELLED)
        resp = admin_client.post(
            admin_refund_url(order.id),
            {"amount": "100.00"},
            format="json",
        )
        assert resp.status_code == 400

    def test_zero_amount_returns_400(self, admin_client, customer):
        order = _make_order(customer, status=OrderStatus.CANCELLED)
        resp = admin_client.post(
            admin_refund_url(order.id),
            {"amount": "0.00", "reason": "x"},
            format="json",
        )
        assert resp.status_code == 400

    def test_customer_at_admin_endpoint_returns_403(self, auth_client, customer):
        # Caso 61
        order = _make_order(customer, status=OrderStatus.CANCELLED)
        resp = auth_client.post(
            admin_refund_url(order.id),
            {"amount": "100.00", "reason": "x"},
            format="json",
        )
        assert resp.status_code == 403

    def test_unauthenticated_returns_401(self, api_client, customer):
        # Caso 58
        order = _make_order(customer)
        resp = api_client.post(admin_refund_url(order.id), {})
        assert resp.status_code == 401
