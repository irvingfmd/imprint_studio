"""
Servicios para la app reviews.
"""

from django.db import transaction

from apps.orders.models import Order, OrderStatus

from .models import Review


class ReviewService:
    @staticmethod
    @transaction.atomic
    def create_review(order: Order, user, rating: int, comment: str = "") -> Review:
        """
        Crea una reseña para un pedido entregado.
        Solo el dueño del pedido puede dejar reseña y solo si está en
        DELIVERED — o el admin en su nombre, después de que el cliente le
        dio la calificación por WhatsApp (ningún cliente inicia sesión en
        el sitio, decisión 2026-10-16). `user` es quien hace la petición
        (cliente o admin); la reseña siempre se atribuye a `order.customer`,
        nunca al admin que la captura.
        """
        if order.status != OrderStatus.DELIVERED:
            raise ValueError("Solo puedes calificar pedidos entregados.")

        if order.customer_id != user.id and not user.is_admin:
            raise ValueError("Solo el dueño del pedido puede dejar una reseña.")

        if Review.objects.filter(order=order).exists():
            raise ValueError("Este pedido ya tiene una reseña.")

        return Review.objects.create(
            order=order,
            customer=order.customer,
            rating=rating,
            comment=comment,
        )
