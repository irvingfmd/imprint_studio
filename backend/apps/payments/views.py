"""
Vistas para la app payments.
"""


from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.orders.selectors import get_order_by_id
from core.permissions import IsAdmin
from core.responses import created_response, error_response, success_response

from . import selectors, services
from .serializers import (
    ConfirmPaymentSerializer,
    ManualConfirmationSerializer,
    OtherPendingPaymentSerializer,
    PaymentSerializer,
    RefundSerializer,
    RejectPaymentSerializer,
)

# --- Vistas para clientes ---








# --- Vistas administrativas ---


class AdminPaymentListView(APIView):
    """Lista todos los pagos con filtros opcionales. Solo administradores."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from django.core.paginator import Paginator

        try:
            page_size = max(1, min(int(request.query_params.get("page_size", 20)), 100))
        except (ValueError, TypeError):
            return error_response(
                "page_size debe ser un entero positivo.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        payments = selectors.get_all_payments(
            payment_type=request.query_params.get("payment_type"),
            payment_method=request.query_params.get("payment_method"),
            payment_status=request.query_params.get("payment_status"),
            order_id=request.query_params.get("order_id"),
            created_from=request.query_params.get("created_from"),
            created_to=request.query_params.get("created_to"),
        )
        paginator = Paginator(payments, page_size)
        page = paginator.get_page(request.query_params.get("page", 1))
        serializer = PaymentSerializer(page.object_list, many=True, context={"request": request})
        return success_response(
            data={
                "count": paginator.count,
                "num_pages": paginator.num_pages,
                "results": serializer.data,
            },
            message="Payments retrieved",
        )


class AdminExportPaymentsCSVView(APIView):
    """Exporta pagos a CSV con filtros opcionales. Solo administradores."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        import csv

        from django.http import HttpResponse

        payments = selectors.get_all_payments(
            payment_status=request.query_params.get("status"),
            created_from=request.query_params.get("created_from"),
            created_to=request.query_params.get("created_to"),
        )

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="pagos.csv"'
        writer = csv.writer(response)
        writer.writerow(["id", "pedido_id", "monto", "tipo", "metodo", "estado", "creado"])
        for p in payments:
            writer.writerow([
                str(p.id),
                str(p.order_id),
                str(p.amount),
                p.payment_type,
                p.payment_method,
                p.payment_status,
                p.created_at.strftime("%Y-%m-%d %H:%M"),
            ])
        return response


class AdminConfirmPaymentView(APIView):
    """Confirma un pago pendiente. Solo administradores."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def put(self, request, payment_id):
        serializer = ConfirmPaymentSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                "Validation error",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        try:
            services.PaymentService.confirm_payment(
                payment_id=str(payment_id),
                confirmed_by=request.user,
                notes=serializer.validated_data.get("notes", ""),
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return success_response(data={}, message="Payment confirmed")


class AdminRejectPaymentView(APIView):
    """Rechaza un pago pendiente. Solo administradores."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def put(self, request, payment_id):
        serializer = RejectPaymentSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                "Validation error",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        try:
            services.PaymentService.reject_payment(
                payment_id=str(payment_id),
                confirmed_by=request.user,
                reason=serializer.validated_data["reason"],
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return success_response(data={}, message="Payment rejected")


class AdminOtherPendingPaymentsView(APIView):
    """
    Otros pedidos del mismo cliente con pago pendiente — para sugerir al
    admin, al confirmar un pago manual, si podría tratarse de la misma
    transferencia combinada. Solo administradores.
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, order_id):
        order = get_order_by_id(str(order_id))
        if not order:
            return error_response("Order not found", status_code=status.HTTP_404_NOT_FOUND)

        payments = selectors.get_other_pending_payments_for_customer(
            customer_id=str(order.customer_id), exclude_order_id=str(order_id)
        )
        serializer = OtherPendingPaymentSerializer(payments, many=True)
        return success_response(
            data={"count": payments.count(), "results": serializer.data},
            message="Other pending payments retrieved",
        )


class AdminManualConfirmationView(APIView):
    """Registra un pago confirmado manualmente para un pedido. Solo administradores."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, order_id):
        serializer = ManualConfirmationSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                "Validation error",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        try:
            services.PaymentService.create_manual_confirmation(
                order_id=str(order_id),
                payment_type=serializer.validated_data["payment_type"],
                payment_method=serializer.validated_data["payment_method"],
                amount=serializer.validated_data["amount"],
                notes=serializer.validated_data.get("notes", ""),
                confirmed_by=request.user,
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return created_response(data={}, message="Manual payment registered")


class AdminRefundView(APIView):
    """Registra un reembolso para un pedido. Solo administradores."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, order_id):
        serializer = RefundSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                "Validation error",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        try:
            services.PaymentService.process_refund(
                order_id=str(order_id),
                amount=serializer.validated_data["amount"],
                reason=serializer.validated_data["reason"],
                confirmed_by=request.user,
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return created_response(data={}, message="Refund registered")
