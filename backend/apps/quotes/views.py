"""
Vistas para la app quotes.
"""

from decimal import Decimal

from django.http import HttpResponse
from rest_framework import status
from rest_framework.parsers import MultiPartParser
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
    QuickQuotePdfSerializer,
    RejectQuoteSerializer,
)

# --- Vistas para clientes ---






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
                discount_code=serializer.validated_data.get("discount_code") or None,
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

        # El admin puede pedir explícitamente la copia sin desglose interno
        # (para reenviarla tal cual al cliente) con ?copy=client.
        as_client_copy = request.query_params.get("copy") == "client"
        viewer_is_admin = request.user.is_admin and not as_client_copy
        pdf_bytes = QuotePDFService.generate(quote, viewer_is_admin=viewer_is_admin)
        short_id = str(quote.id)[:8]
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="cotizacion-{short_id}.pdf"'
        return response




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
                finish_level=serializer.validated_data.get("finish_level"),
                labor_entries=serializer.validated_data.get("labor_entries", []),
                profit_margin_percentage=serializer.validated_data.get("profit_margin_percentage"),
                items=serializer.validated_data.get("items", []),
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


class PublicClientTiersView(APIView):
    """
    Tipos de cliente activos con su margen para la calculadora pública
    (los mismos que ya se ven en esa página; nada más de la configuración se expone).
    """

    permission_classes = [AllowAny]

    def get(self, request):
        from apps.configuration.services import tier_margins
        from apps.configuration.models import BusinessConfig

        config = BusinessConfig.objects.filter(is_active=True).first()
        tiers = [{"name": t["name"], "margin": str(t["margin"])} for t in tier_margins(config)]
        return success_response(data=tiers, message="Client tiers retrieved")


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
                finish_level=serializer.validated_data.get("finish_level"),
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


class AdminQuickQuotePdfView(APIView):
    """
    PDF de una cotización rápida para alguien que pregunta precio sin cuenta
    ni pedido registrado (ej. por WhatsApp) — el admin captura nombre y
    teléfono a mano. Misma fórmula oficial que CalculatorView, nada se
    persiste en BD. ?copy=client da la copia sin desglose de costos, lista
    para reenviar tal cual (mismo patrón que QuotePDFView).
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        serializer = QuickQuotePdfSerializer(data=request.data)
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
                finish_level=serializer.validated_data.get("finish_level"),
                labor_entries=serializer.validated_data.get("labor_entries", []),
                profit_margin_percentage=serializer.validated_data.get("profit_margin_percentage"),
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        as_client_copy = request.query_params.get("copy") == "client"
        pdf_bytes = QuotePDFService.generate_quick_quote(
            customer_name=serializer.validated_data["customer_name"],
            customer_phone=serializer.validated_data["customer_phone"],
            result=result,
            priority=serializer.validated_data["priority"],
            viewer_is_admin=not as_client_copy,
            items=serializer.validated_data.get("items", []),
        )
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="cotizacion-rapida.pdf"'
        return response


class AdminProfitabilityReportView(APIView):
    """Rentabilidad agregada por impresora, a partir de cotizaciones aceptadas. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        rows = services.ProfitabilityReportService.by_printer()
        return success_response(
            data={"results": [{k: str(v) if isinstance(v, Decimal) else v for k, v in row.items()} for row in rows]},
            message="Profitability report retrieved",
        )


class AdminParseSlicedFileView(APIView):
    """POST /api/v1/admin/calculator/parse-3mf/ — lee gramos, horas y colores por placa; no guarda nada."""

    permission_classes = [IsAuthenticated, IsAdmin]
    parser_classes = [MultiPartParser]
    MAX_BYTES = 200 * 1024 * 1024

    def post(self, request):
        upload = request.FILES.get("file")
        if not upload:
            return error_response("Sube un archivo .gcode.3mf.")
        if not upload.name.lower().endswith(".3mf"):
            return error_response("El archivo debe ser .gcode.3mf de Bambu Studio.")
        if upload.size > self.MAX_BYTES:
            return error_response("El archivo pesa más de 200 MB.")
        try:
            plates = services.parse_sliced_3mf(upload)
        except ValueError as exc:
            return error_response(str(exc))
        return success_response(data={"plates": plates}, message="File parsed")
