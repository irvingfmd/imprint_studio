"""
Selectores para la app payments.
Encapsulan las consultas a la base de datos.
"""

from django.db.models import QuerySet

from .models import Payment, PaymentStatus






def get_other_pending_payments_for_customer(customer_id: str, exclude_order_id: str) -> QuerySet:
    """
    Pagos pendientes de OTROS pedidos del mismo cliente — usado para sugerir
    al admin, al confirmar manualmente un pago, si este cliente tiene otro
    pedido esperando pago que podría venir en la misma transferencia.
    """
    return (
        Payment.objects.filter(
            payment_status=PaymentStatus.PENDING,
            is_deleted=False,
            order__customer_id=customer_id,
            order__is_deleted=False,
        )
        .exclude(order_id=exclude_order_id)
        .select_related("order")
        .order_by("-created_at")
    )




def get_all_payments(
    payment_type: str | None = None,
    payment_method: str | None = None,
    payment_status: str | None = None,
    order_id: str | None = None,
    created_from: str | None = None,
    created_to: str | None = None,
) -> QuerySet:
    """Retorna pagos con filtros opcionales. Para uso administrativo."""
    qs = Payment.objects.filter(is_deleted=False).select_related("order", "confirmed_by")

    if payment_type:
        qs = qs.filter(payment_type=payment_type)
    if payment_method:
        qs = qs.filter(payment_method=payment_method)
    if payment_status:
        qs = qs.filter(payment_status=payment_status)
    if order_id:
        qs = qs.filter(order_id=order_id)
    if created_from:
        qs = qs.filter(created_at__gte=created_from)
    if created_to:
        qs = qs.filter(created_at__lte=created_to)

    return qs.order_by("-created_at")
