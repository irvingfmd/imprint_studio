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
