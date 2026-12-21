"""
Vistas para la app shipping.
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.orders.selectors import get_order_by_id
from core.permissions import IsAdmin
from core.responses import created_response, error_response, success_response

from . import selectors, services
from .serializers import (
    CreateShipmentSerializer,
    ShippingAddressCreateSerializer,
)

# --- Vistas de direcciones de envío (clientes) ---








# --- Vistas administrativas ---


class AdminSetShippingAddressView(APIView):
    """
    Captura la dirección de envío de un pedido a nombre del cliente — ningún
    cliente inicia sesión en el sitio (decisión 2026-10-16), así que el
    admin la escribe después de que el cliente se la da por WhatsApp. Crea
    la dirección para el cliente dueño del pedido (no para el admin) y la
    asigna al pedido en un solo paso — mismo servicio que ya usaba el
    cliente para sí mismo, sin tocar su lógica.
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, order_id):
        order = get_order_by_id(str(order_id))
        if not order:
            return error_response("Order not found", status_code=status.HTTP_404_NOT_FOUND)

        serializer = ShippingAddressCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        address = services.ShippingAddressService.create_address(
            user=order.customer,
            data=serializer.validated_data,
        )

        from apps.orders import services as order_services

        try:
            order_services.OrderService.assign_shipping_address(
                order=order,
                address_id=str(address.id),
                user=order.customer,
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return created_response(
            data={"id": str(address.id)},
            message="Shipping address created and assigned",
        )


class AdminCreateShipmentView(APIView):
    """Crea un envío para un pedido. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, order_id):
        serializer = CreateShipmentSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        order = get_order_by_id(str(order_id))
        if not order:
            return error_response("Order not found", status_code=status.HTTP_404_NOT_FOUND)

        try:
            shipment = services.ShipmentService.create_shipment(
                order=order,
                carrier_name=serializer.validated_data.get("carrier_name", ""),
                tracking_number=serializer.validated_data.get("tracking_number", ""),
                shipping_cost=serializer.validated_data.get("shipping_cost", 0),
                shipping_notes=serializer.validated_data.get("shipping_notes", ""),
                created_by=request.user,
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return created_response(
            data={"shipment_id": str(shipment.id)},
            message="Shipment created",
        )


class AdminMarkShipmentDeliveredView(APIView):
    """Marca un envío como entregado. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def put(self, request, shipment_id):
        shipment = selectors.get_shipment_by_id(str(shipment_id))
        if not shipment:
            return error_response("Shipment not found", status_code=status.HTTP_404_NOT_FOUND)

        try:
            services.ShipmentService.mark_delivered(shipment=shipment, admin=request.user)
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return success_response(data={}, message="Shipment marked as delivered")
