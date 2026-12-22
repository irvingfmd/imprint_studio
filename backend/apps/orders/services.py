"""
Servicios para la app orders.
Toda la lógica de negocio de pedidos vive aquí.
"""

from django.db import transaction

from .models import EventType, InternalNote, Order, OrderEvent, OrderStatus, RequestFile, RequestType


class OrderService:
    @staticmethod
    @transaction.atomic
    def create_order(customer, data: dict) -> Order:
        """
        Crea un nuevo pedido.
        Estado inicial: RECEIVED para REFERENCE, PENDING_ANALYSIS para PRINTABLE_FILE y WEB_MODEL.
        """
        request_type = data["request_type"]
        initial_status = OrderStatus.RECEIVED if request_type == RequestType.REFERENCE else OrderStatus.PENDING_ANALYSIS

        order = Order.objects.create(
            customer=customer,
            request_type=request_type,
            title=data["title"],
            description=data["description"],
            color=data.get("color", ""),
            quantity=data["quantity"],
            dimensions_notes=data.get("dimensions_notes", ""),
            priority=data.get("priority", "NORMAL"),
            delivery_method=data.get("delivery_method", "PICKUP"),
            status=initial_status,
        )

        OrderEvent.objects.create(
            order=order,
            event_type=EventType.ORDER_CREATED,
            event_description=f"Pedido «{order.title}» creado.",
            metadata={"request_type": request_type, "priority": order.priority},
            created_by=customer,
        )

        from apps.notifications.services import NotificationService

        # on_commit: la notificación (HTTP a WhatsApp / SMTP) no debe
        # mantener la transacción de base de datos abierta esperando una
        # llamada externa — se dispara solo si el commit tiene éxito.
        transaction.on_commit(lambda: NotificationService.notify_admin_new_order(order))

        return order


    @staticmethod
    @transaction.atomic
    def assign_shipping_address(order: Order, address_id: str, user) -> Order:
        """Asigna una dirección de envío al pedido. La dirección debe pertenecer al usuario."""
        from apps.shipping.models import ShippingAddress

        try:
            address = ShippingAddress.objects.get(id=address_id, user=user)
        except ShippingAddress.DoesNotExist:
            raise ValueError("Dirección no encontrada o no pertenece al usuario.")

        order.shipping_address = address
        order.save(update_fields=["shipping_address_id", "updated_at"])

        OrderEvent.objects.create(
            order=order,
            event_type=EventType.SHIPPING_ADDRESS_UPDATED,
            event_description=f"Dirección de envío asignada: {address.address_name}.",
            metadata={"address_id": str(address.id)},
            created_by=user,
        )

        return order

    @staticmethod
    @transaction.atomic
    def upload_file(
        order: Order,
        file_url: str,
        file_type: str,
        original_filename: str,
        mime_type: str,
        file_size_bytes: int,
        user,
    ) -> RequestFile:
        """Adjunta un archivo a un pedido y registra el evento correspondiente."""
        request_file = RequestFile.objects.create(
            order=order,
            uploaded_by=user,
            file_type=file_type,
            file_url=file_url,
            original_filename=original_filename,
            mime_type=mime_type,
            file_size_bytes=file_size_bytes,
        )

        OrderEvent.objects.create(
            order=order,
            event_type=EventType.FILE_UPLOADED,
            event_description=f"Archivo «{original_filename}» adjuntado.",
            metadata={
                "file_id": str(request_file.id),
                "file_type": file_type,
                "filename": original_filename,
            },
            created_by=user,
        )

        return request_file

    @staticmethod
    @transaction.atomic
    def delete_order(order: Order) -> None:
        """
        Elimina lógicamente un pedido (is_deleted=True) — para limpiar
        pedidos de prueba o creados por error. Solo admin (ver
        AdminOrderDetailView.delete). Nunca se borra físicamente: los FK
        RESTRICT de quotes/payments/files/eventos lo impedirían, y además
        se perdería el historial. Bloqueado si el pedido tiene algún pago
        confirmado — un pedido con dinero real de por medio no se borra,
        se cancela (OrderStatusTransitionService.cancel_order).
        """
        from django.utils import timezone

        from apps.payments.models import Payment, PaymentStatus

        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.is_deleted:
            raise ValueError("El pedido ya está eliminado.")
        if Payment.objects.filter(order=order, payment_status=PaymentStatus.CONFIRMED).exists():
            raise ValueError("No se puede eliminar un pedido con pagos confirmados. Cancélalo en su lugar.")

        order.is_deleted = True
        order.deleted_at = timezone.now()
        order.save(update_fields=["is_deleted", "deleted_at", "updated_at"])

    @staticmethod
    def delete_orders(order_ids: list[str]) -> dict:
        """
        Elimina lógicamente varios pedidos a la vez (selección múltiple en
        el panel admin) — no es una sola transacción: cada pedido se borra
        de forma independiente con delete_order(), así que si uno falla
        (pago confirmado, no encontrado, ya eliminado) los demás igual se
        eliminan. Retorna qué se borró y qué no, con la razón de cada uno.
        """
        deleted: list[str] = []
        failed: list[dict] = []
        for order_id in order_ids:
            try:
                order = Order.objects.get(pk=order_id, is_deleted=False)
            except Order.DoesNotExist:
                failed.append({"id": str(order_id), "reason": "Pedido no encontrado o ya eliminado."})
                continue
            try:
                OrderService.delete_order(order)
                deleted.append(str(order_id))
            except ValueError as e:
                failed.append({"id": str(order_id), "reason": str(e)})
        return {"deleted": deleted, "failed": failed}


class InternalNoteService:
    @staticmethod
    def create_note(order: Order, user, content: str) -> InternalNote:
        return InternalNote.objects.create(
            order=order,
            created_by=user,
            content=content,
        )


def real_profit_by_month(since) -> list[dict]:
    """
    Ganancia real de los pedidos entregados desde `since`, agrupada por mes de entrega.

    Ganancia real = lo cobrado (total_price, ya con descuento y redondeo) − IVA − costo
    (subtotal: material, luz, mano de obra, acabado, empaque, riesgo, depreciación y envío).
    A diferencia de `profit_amount`, sí descuenta los descuentos aplicados al aceptar.
    Solo cuenta pedidos DELIVERED: lo que ya salió de la impresora y se entregó.
    También suma las ventas de piezas en existencia (catálogo): (precio − costo congelado) × piezas,
    sin restar IVA (se venden a precio final, sin factura).
    ponytail: la mano de obra cuenta como costo aunque la hagas tú; si quieres verla
    como ganancia propia, súmala aparte.
    """
    from decimal import Decimal

    from django.db.models import Count, F, Sum
    from django.db.models.functions import TruncMonth

    from apps.quotes.models import Quote, QuoteStatus

    rows = (
        Quote.objects.filter(
            quote_status=QuoteStatus.ACCEPTED,
            is_deleted=False,
            order__is_deleted=False,
            order__status=OrderStatus.DELIVERED,
            order__delivered_at__gte=since,
        )
        .annotate(month=TruncMonth("order__delivered_at"))
        .values("month")
        .annotate(
            profit=Sum(F("total_price") - F("tax_amount") - F("subtotal")),
            hours=Sum("print_time_hours"),
            orders=Count("order", distinct=True),
        )
        .order_by("month")
    )
    from apps.catalog.models import StockSale

    months: dict = {}
    for r in rows:
        months[r["month"]] = {"profit": r["profit"] or Decimal("0"), "hours": r["hours"] or Decimal("0"), "orders": r["orders"], "stock_sales": 0}
    sale_rows = (
        StockSale.objects.filter(sold_at__gte=since)
        .annotate(month=TruncMonth("sold_at"))
        .values("month")
        .annotate(
            profit=Sum((F("unit_price") - F("unit_cost")) * F("quantity")),
            hours=Sum(F("print_hours_per_piece") * F("quantity")),
            sales=Count("id"),
        )
    )
    for r in sale_rows:
        m = months.setdefault(r["month"], {"profit": Decimal("0"), "hours": Decimal("0"), "orders": 0, "stock_sales": 0})
        m["profit"] += r["profit"] or Decimal("0")
        m["hours"] += r["hours"] or Decimal("0")
        m["stock_sales"] = r["sales"]

    result = []
    for month in sorted(months):
        m = months[month]
        profit = Decimal(m["profit"]).quantize(Decimal("0.01"))
        hours = Decimal(m["hours"]).quantize(Decimal("0.01"))
        per_hour = (profit / hours).quantize(Decimal("0.01")) if hours > 0 else None
        result.append({
            "month": month.strftime("%Y-%m"),
            "profit": str(profit),
            "print_hours": str(hours),
            "profit_per_hour": str(per_hour) if per_hour is not None else None,
            "orders": m["orders"],
            "stock_sales": m["stock_sales"],
        })
    return result
