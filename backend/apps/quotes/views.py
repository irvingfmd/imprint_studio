"""
Vistas para la app quotes.
"""

import os
from decimal import Decimal

from django.core.exceptions import ObjectDoesNotExist
from django.http import HttpResponse
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from apps.orders.selectors import get_order_by_id
from core.permissions import IsAdmin, is_owner_or_admin
from core.responses import created_response, error_response, success_response
from core.throttles import QuoteEstimateThrottle

from . import selectors, services
from .pdf_service import QuotePDFService
from .serializers import (
    AcceptQuoteSerializer,
    CalculateSerializer,
    CreateQuoteSerializer,
    PublicEstimatePdfSerializer,
    PublicLaborTaskTypeSerializer,
    PublicManualEstimateSerializer,
    PublicPrinterSerializer,
    QuoteSerializer,
    QuoteSnapshotSerializer,
    RejectQuoteSerializer,
)

# --- Vistas para clientes ---


class QuoteDetailView(APIView):
    """Detalle de una cotización. Solo el propietario del pedido o admin."""

    permission_classes = [IsAuthenticated]

    def get(self, request, quote_id):
        quote = selectors.get_quote_by_id(str(quote_id))
        if not quote:
            return error_response("Quote not found", status_code=status.HTTP_404_NOT_FOUND)
        if not is_owner_or_admin(request, quote):
            return error_response("Permission denied", status_code=status.HTTP_403_FORBIDDEN)
        serializer = QuoteSerializer(quote)
        return success_response(data=serializer.data, message="Quote retrieved")


class OrderQuoteListView(APIView):
    """Lista las cotizaciones de un pedido."""

    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        order = get_order_by_id(str(order_id))
        if not order:
            return error_response("Order not found", status_code=status.HTTP_404_NOT_FOUND)
        if not is_owner_or_admin(request, order):
            return error_response("Permission denied", status_code=status.HTTP_403_FORBIDDEN)

        quotes = selectors.get_quotes_for_order(str(order_id))
        serializer = QuoteSerializer(quotes, many=True)
        return success_response(
            data={"count": quotes.count(), "results": serializer.data},
            message="Quotes retrieved",
        )


class AcceptQuoteView(APIView):
    """El cliente acepta una cotización y elige modalidad de pago."""

    permission_classes = [IsAuthenticated]

    def put(self, request, quote_id):
        serializer = AcceptQuoteSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        quote = selectors.get_quote_by_id(str(quote_id))
        if not quote:
            return error_response("Quote not found", status_code=status.HTTP_404_NOT_FOUND)
        if not is_owner_or_admin(request, quote):
            return error_response("Permission denied", status_code=status.HTTP_403_FORBIDDEN)

        try:
            services.QuoteService.accept_quote(
                quote=quote,
                payment_option=serializer.validated_data["payment_option"],
                user=request.user,
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return success_response(data={}, message="Quote accepted")


class RejectQuoteView(APIView):
    """El cliente rechaza una cotización."""

    permission_classes = [IsAuthenticated]

    def put(self, request, quote_id):
        serializer = RejectQuoteSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        quote = selectors.get_quote_by_id(str(quote_id))
        if not quote:
            return error_response("Quote not found", status_code=status.HTTP_404_NOT_FOUND)
        if not is_owner_or_admin(request, quote):
            return error_response("Permission denied", status_code=status.HTTP_403_FORBIDDEN)

        try:
            services.QuoteService.reject_quote(
                quote=quote,
                user=request.user,
                reason=serializer.validated_data.get("reason", ""),
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return success_response(data={}, message="Quote rejected")


class QuotePDFView(APIView):
    """Descarga el PDF de una cotización. Propietario del pedido o admin."""

    permission_classes = [IsAuthenticated]

    def get(self, request, quote_id):
        quote = selectors.get_quote_by_id(str(quote_id))
        if not quote:
            return error_response("Quote not found", status_code=status.HTTP_404_NOT_FOUND)
        if not is_owner_or_admin(request, quote):
            return error_response("Permission denied", status_code=status.HTTP_403_FORBIDDEN)

        pdf_bytes = QuotePDFService.generate(quote, viewer_is_admin=request.user.is_admin)
        short_id = str(quote.id)[:8]
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="cotizacion-{short_id}.pdf"'
        return response


class QuoteSnapshotView(APIView):
    """Snapshot de configuración usado al generar la cotización. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, quote_id):
        quote = selectors.get_quote_by_id(str(quote_id))
        if not quote:
            return error_response("Quote not found", status_code=status.HTTP_404_NOT_FOUND)
        try:
            snapshot = quote.snapshot
        except ObjectDoesNotExist:
            return error_response("Snapshot not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = QuoteSnapshotSerializer(snapshot)
        return success_response(data=serializer.data, message="Snapshot retrieved")


# --- Vistas administrativas ---


class AdminCreateQuoteView(APIView):
    """Crea una cotización para un pedido con datos de Bambu Studio. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, order_id):
        serializer = CreateQuoteSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        order = get_order_by_id(str(order_id))
        if not order:
            return error_response("Order not found", status_code=status.HTTP_404_NOT_FOUND)

        try:
            quote = services.QuoteService.create_quote(
                order=order,
                weight_grams=serializer.validated_data["weight_grams"],
                print_time_hours=serializer.validated_data["print_time_hours"],
                shipping_cost=serializer.validated_data.get("shipping_cost", 0),
                created_by=request.user,
                printer_id=str(serializer.validated_data["printer_id"])
                if serializer.validated_data.get("printer_id")
                else None,
                include_post_processing=serializer.validated_data.get("include_post_processing", True),
                labor_entries=serializer.validated_data.get("labor_entries", []),
                profit_margin_percentage=serializer.validated_data.get("profit_margin_percentage"),
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return created_response(
            data={"quote_id": str(quote.id), "total_price": str(quote.total_price)},
            message="Quote created",
        )


class AdminExpireQuoteView(APIView):
    """Marca una cotización como expirada. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def put(self, request, quote_id):
        quote = selectors.get_quote_by_id(str(quote_id))
        if not quote:
            return error_response("Quote not found", status_code=status.HTTP_404_NOT_FOUND)

        try:
            services.QuoteService.expire_quote(quote=quote, admin=request.user)
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return success_response(data={}, message="Quote expired")


class PublicQuoteEstimateView(APIView):
    """Estimado público a partir de un STL. No guarda nada en BD."""

    permission_classes = [AllowAny]
    throttle_classes = [QuoteEstimateThrottle]

    def post(self, request):
        uploaded_file = request.FILES.get("file")
        if not uploaded_file:
            return error_response("Se requiere un archivo STL.", status_code=status.HTTP_400_BAD_REQUEST)

        # Endpoint público sin autenticar: límite más estricto que la subida
        # de archivos de un pedido real — el parseo de STL es un bucle puro
        # de Python, así que un archivo grande tiene un costo de CPU real
        # por petición (ver stl_service.py).
        if uploaded_file.size > 8 * 1024 * 1024:
            return error_response("El archivo no puede superar los 8 MB.", status_code=status.HTTP_400_BAD_REQUEST)

        ext = os.path.splitext(uploaded_file.name)[1].lower()
        if ext != ".stl":
            return error_response("Solo se aceptan archivos STL.", status_code=status.HTTP_400_BAD_REQUEST)

        from .stl_service import estimate_from_stl

        try:
            data = uploaded_file.read()
            estimate = estimate_from_stl(data, max_triangles=150_000)
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        try:
            result = services.QuoteCalculatorService.calculate(
                weight_grams=estimate["estimated_weight_grams"],
                print_time_hours=estimate["estimated_print_time_hours"],
                priority="NORMAL",
                shipping_cost=Decimal("0.00"),
                full_payment_selected=False,
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        result.pop("config", None)
        result.pop("printer", None)
        result.pop("labor_entries_detail", None)
        result.pop("profit_margin_percentage_used", None)
        return success_response(
            data={
                "weight_grams": str(estimate["estimated_weight_grams"]),
                "print_time_hours": str(estimate["estimated_print_time_hours"]),
                "volume_cm3": estimate["volume_cm3"],
                **{k: str(v) for k, v in result.items()},
            },
            message="Estimate calculated",
        )


class PublicManualEstimateView(APIView):
    """
    Igual que PublicQuoteEstimateView pero sin STL — para quien ya sabe el
    peso y el tiempo de impresión de su pieza y no tiene el archivo a la
    mano. No guarda nada en BD.
    """

    permission_classes = [AllowAny]
    throttle_classes = [QuoteEstimateThrottle]

    def post(self, request):
        serializer = PublicManualEstimateSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        printer_id = serializer.validated_data.get("printer_id")
        printer = None
        if printer_id:
            from apps.configuration.models import Printer

            try:
                printer = Printer.objects.get(id=printer_id, is_active=True)
            except Printer.DoesNotExist:
                return error_response("Impresora no encontrada o inactiva.", status_code=status.HTTP_400_BAD_REQUEST)

        try:
            result = services.QuoteCalculatorService.calculate(
                weight_grams=serializer.validated_data["weight_grams"],
                print_time_hours=serializer.validated_data["print_time_hours"],
                priority="NORMAL",
                shipping_cost=serializer.validated_data["shipping_cost"],
                full_payment_selected=False,
                include_post_processing=serializer.validated_data["include_post_processing"],
                printer=printer,
                labor_entries=serializer.validated_data.get("labor_entries"),
                profit_margin_percentage=serializer.validated_data.get("profit_margin_percentage"),
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        result.pop("config", None)
        result.pop("printer", None)
        result.pop("labor_entries_detail", None)
        result.pop("profit_margin_percentage_used", None)
        return success_response(
            data={
                "weight_grams": str(serializer.validated_data["weight_grams"]),
                "print_time_hours": str(serializer.validated_data["print_time_hours"]),
                "volume_cm3": None,
                **{k: str(v) for k, v in result.items()},
            },
            message="Estimate calculated",
        )


class PublicPrinterListView(APIView):
    """Catálogo de impresoras activas — para el selector del cotizador público. Sin datos internos."""

    permission_classes = [AllowAny]

    def get(self, request):
        from apps.configuration.models import Printer

        printers = Printer.objects.filter(is_active=True).order_by("name")
        return success_response(
            data={"results": PublicPrinterSerializer(printers, many=True).data},
            message="Printers retrieved",
        )


class PublicLaborTaskTypeListView(APIView):
    """Catálogo de categorías de mano de obra activas — para el cotizador público. Sin datos internos."""

    permission_classes = [AllowAny]

    def get(self, request):
        from apps.configuration.models import LaborTaskType

        task_types = LaborTaskType.objects.filter(is_active=True).order_by("display_order", "name")
        return success_response(
            data={"results": PublicLaborTaskTypeSerializer(task_types, many=True).data},
            message="Labor task types retrieved",
        )


class PublicEstimatePdfView(APIView):
    """
    Genera el PDF de la calculadora pública a partir de los números que el
    frontend ya calculó. No guarda nada en BD ni recalcula nada — ver
    PublicEstimatePdfSerializer.
    """

    permission_classes = [AllowAny]
    throttle_classes = [QuoteEstimateThrottle]

    def post(self, request):
        serializer = PublicEstimatePdfSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        pdf_bytes = QuotePDFService.generate_public_estimate(serializer.validated_data)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="cotizacion-expres.pdf"'
        return response


class PublicElectricityRateLookupView(APIView):
    """
    Consulta pública de la zona CFE y tarifa de referencia por código postal.
    Misma tabla de zonas que usa el admin — es un dato de lectura (no una
    regla de negocio configurable), no requiere autenticación.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        from apps.configuration.utils.cfe_rates import lookup_cfe

        postal_code = request.query_params.get("postal_code", "").strip()
        if not postal_code or not postal_code.isdigit() or len(postal_code) != 5:
            return error_response("Ingresa un código postal de 5 dígitos.")

        result = lookup_cfe(postal_code)
        if result is None:
            return error_response(
                f"No se encontró información CFE para el CP {postal_code}. Verifica tu tarifa en tu recibo o en cfe.mx"
            )

        return success_response(data=result, message="Tarifa CFE consultada")


class CalculatorView(APIView):
    """Calcula el precio de una cotización sin guardarla. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        serializer = CalculateSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        printer_id = serializer.validated_data.get("printer_id")
        printer = None
        if printer_id:
            from apps.configuration.models import Printer

            try:
                printer = Printer.objects.get(id=printer_id, is_active=True)
            except Printer.DoesNotExist:
                return error_response("Impresora no encontrada o inactiva.", status_code=status.HTTP_400_BAD_REQUEST)

        try:
            result = services.QuoteCalculatorService.calculate(
                weight_grams=serializer.validated_data["weight_grams"],
                print_time_hours=serializer.validated_data["print_time_hours"],
                priority=serializer.validated_data["priority"],
                shipping_cost=serializer.validated_data.get("shipping_cost", 0),
                full_payment_selected=serializer.validated_data.get("full_payment_selected", False),
                printer=printer,
                include_post_processing=serializer.validated_data.get("include_post_processing", True),
                labor_entries=serializer.validated_data.get("labor_entries", []),
                profit_margin_percentage=serializer.validated_data.get("profit_margin_percentage"),
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        result.pop("config", None)
        result.pop("printer", None)
        result.pop("labor_entries_detail", None)
        result.pop("profit_margin_percentage_used", None)
        return success_response(data=result, message="Calculation completed")
