"""Tests de servicios para la app reviews."""

import pytest

from apps.authentication.models import User
from apps.orders.models import Order, OrderStatus, RequestType
from apps.reviews.models import Review
from apps.reviews.services import ReviewService


def _make_order(customer, status=OrderStatus.DELIVERED) -> Order:
    return Order.objects.create(
        customer=customer,
        title="Pedido test",
        request_type=RequestType.REFERENCE,
        status=status,
        quantity=1,
    )


@pytest.mark.django_db
class TestCreateReview:
    def test_crea_review_para_pedido_entregado(self, customer):
        order = _make_order(customer)
        review = ReviewService.create_review(order=order, user=customer, rating=5)
        assert review.id is not None
        assert review.rating == 5
        assert review.order_id == order.id

    def test_rating_y_comment(self, customer):
        order = _make_order(customer)
        review = ReviewService.create_review(order=order, user=customer, rating=3, comment="Bien")
        assert review.comment == "Bien"

    def test_comment_vacio_por_defecto(self, customer):
        order = _make_order(customer)
        review = ReviewService.create_review(order=order, user=customer, rating=4)
        assert review.comment == ""

    def test_no_permite_review_si_no_es_delivered(self, customer):
        for status in [
            OrderStatus.RECEIVED, OrderStatus.PENDING_DEPOSIT,
            OrderStatus.PRINTING, OrderStatus.READY,
        ]:
            order = _make_order(customer, status=status)
            with pytest.raises(ValueError, match="entregados"):
                ReviewService.create_review(order=order, user=customer, rating=5)

    def test_no_permite_review_de_otro_cliente_no_admin(self, customer):
        order = _make_order(customer)
        otro = User.objects.create_user(phone="+529611099897", first_name="Otro")
        with pytest.raises(ValueError, match="dueño"):
            ReviewService.create_review(order=order, user=otro, rating=5)

    def test_admin_puede_capturar_review_en_nombre_del_cliente(self, customer, admin_user):
        # Ningún cliente inicia sesión en el sitio (decisión 2026-10-16) —
        # el admin la captura después de que el cliente la dio por WhatsApp.
        order = _make_order(customer)
        review = ReviewService.create_review(order=order, user=admin_user, rating=5, comment="Excelente")
        assert review.customer_id == customer.id

    def test_no_permite_segunda_review(self, customer):
        order = _make_order(customer)
        ReviewService.create_review(order=order, user=customer, rating=5)
        with pytest.raises(ValueError, match="ya tiene"):
            ReviewService.create_review(order=order, user=customer, rating=4)

    def test_review_queda_guardada_en_bd(self, customer):
        order = _make_order(customer)
        ReviewService.create_review(order=order, user=customer, rating=2)
        assert Review.objects.filter(order=order).count() == 1
