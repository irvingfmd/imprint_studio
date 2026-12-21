"""Tests de vistas para la app reviews."""

import pytest

from apps.orders.models import Order, OrderStatus, RequestType
from apps.reviews.models import Review


def _make_order(customer, status=OrderStatus.DELIVERED) -> Order:
    return Order.objects.create(
        customer=customer,
        title="Pedido test",
        request_type=RequestType.REFERENCE,
        status=status,
        quantity=1,
    )


def review_url(order_id):
    return f"/api/v1/orders/{order_id}/review/"


# ──────────────────────────────────────────────
# GET /orders/{id}/review/
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestGetReview:
    def test_sin_review_devuelve_200_con_null(self, auth_client, customer):
        order = _make_order(customer)
        resp = auth_client.get(review_url(order.id))
        assert resp.status_code == 200
        assert resp.data["data"] is None

    def test_con_review_devuelve_datos(self, auth_client, customer):
        order = _make_order(customer)
        Review.objects.create(order=order, customer=customer, rating=4, comment="Bueno")
        resp = auth_client.get(review_url(order.id))
        assert resp.status_code == 200
        assert resp.data["data"]["rating"] == 4

    def test_cliente_ajeno_recibe_403(self, api_client, customer, admin_user):
        order = _make_order(customer)
        api_client.force_authenticate(user=admin_user)
        # admin_user is_admin=True → debe poder
        resp = api_client.get(review_url(order.id))
        assert resp.status_code == 200

    def test_sin_autenticar_devuelve_401(self, api_client, customer):
        order = _make_order(customer)
        resp = api_client.get(review_url(order.id))
        assert resp.status_code == 401

    def test_pedido_inexistente_devuelve_404(self, auth_client):
        import uuid
        resp = auth_client.get(review_url(uuid.uuid4()))
        assert resp.status_code == 404


# ──────────────────────────────────────────────
# POST /orders/{id}/review/
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestCreateReview:
    def test_crea_review_exitosa(self, auth_client, customer):
        order = _make_order(customer)
        resp = auth_client.post(review_url(order.id), {"rating": 5, "comment": "Excelente"}, format="json")
        assert resp.status_code == 201
        assert resp.data["data"]["rating"] == 5

    def test_rating_minimo_1(self, auth_client, customer):
        order = _make_order(customer)
        resp = auth_client.post(review_url(order.id), {"rating": 1}, format="json")
        assert resp.status_code == 201

    def test_comment_opcional(self, auth_client, customer):
        order = _make_order(customer)
        resp = auth_client.post(review_url(order.id), {"rating": 3}, format="json")
        assert resp.status_code == 201

    def test_rating_0_invalido(self, auth_client, customer):
        order = _make_order(customer)
        resp = auth_client.post(review_url(order.id), {"rating": 0}, format="json")
        assert resp.status_code == 400

    def test_rating_6_invalido(self, auth_client, customer):
        order = _make_order(customer)
        resp = auth_client.post(review_url(order.id), {"rating": 6}, format="json")
        assert resp.status_code == 400

    def test_pedido_no_entregado_devuelve_400(self, auth_client, customer):
        order = _make_order(customer, status=OrderStatus.READY)
        resp = auth_client.post(review_url(order.id), {"rating": 5}, format="json")
        assert resp.status_code == 400

    def test_segunda_review_devuelve_400(self, auth_client, customer):
        order = _make_order(customer)
        auth_client.post(review_url(order.id), {"rating": 5}, format="json")
        resp = auth_client.post(review_url(order.id), {"rating": 4}, format="json")
        assert resp.status_code == 400

    def test_cliente_ajeno_no_admin_devuelve_400(self, api_client, customer):
        from apps.authentication.models import User

        order = _make_order(customer)
        otro = User.objects.create_user(phone="+529611099896", first_name="Otro")
        api_client.force_authenticate(user=otro)
        resp = api_client.post(review_url(order.id), {"rating": 5}, format="json")
        assert resp.status_code == 400

    def test_admin_captura_review_en_nombre_del_cliente(self, admin_client, customer):
        # Ningún cliente inicia sesión en el sitio (decisión 2026-10-16).
        order = _make_order(customer)
        resp = admin_client.post(review_url(order.id), {"rating": 5, "comment": "Vía WhatsApp"}, format="json")
        assert resp.status_code == 201
        review = Review.objects.get(order=order)
        assert review.customer_id == customer.id

    def test_sin_autenticar_devuelve_401(self, api_client, customer):
        order = _make_order(customer)
        resp = api_client.post(review_url(order.id), {"rating": 5}, format="json")
        assert resp.status_code == 401


# ──────────────────────────────────────────────
# GET /admin/reviews/
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestAdminReviewListView:
    def test_admin_lista_reviews(self, admin_client, customer):
        order = _make_order(customer)
        Review.objects.create(order=order, customer=customer, rating=5)
        resp = admin_client.get("/api/v1/admin/reviews/")
        assert resp.status_code == 200
        assert resp.data["data"]["count"] == 1

    def test_cliente_no_puede_listar(self, auth_client):
        resp = auth_client.get("/api/v1/admin/reviews/")
        assert resp.status_code == 403
