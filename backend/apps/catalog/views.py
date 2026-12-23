"""Vistas admin de la app catalog."""

from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.configuration.selectors import get_active_business_config
from core.permissions import IsAdmin
from core.responses import created_response, error_response, success_response

from . import services
from .models import Product, Season
from .serializers import ProductSerializer



def _get_product(product_id) -> Product | None:
    return Product.objects.select_related("material", "printer").filter(id=product_id).first()


class AdminProductListCreateView(APIView):
    """GET/POST /api/v1/admin/catalog/products/ (`?season=`)."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        products = Product.objects.select_related("material", "printer")
        season = request.query_params.get("season")
        if season:
            if season not in Season.values:
                return error_response("Temporada no válida.")
            products = products.filter(season=season)
        data = ProductSerializer(products, many=True, context={"config": get_active_business_config()}).data
        return success_response(data={"count": len(data), "results": data}, message="Products retrieved")

    def post(self, request):
        serializer = ProductSerializer(data=request.data, context={"config": get_active_business_config()})
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)
        serializer.save()
        return created_response(data=serializer.data, message="Product created")


class AdminProductPreviewView(APIView):
    """POST /api/v1/admin/catalog/products/preview/ — precios de un producto sin guardarlo."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        serializer = ProductSerializer(data=request.data, context={"config": get_active_business_config()})
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)
        product = Product(**serializer.validated_data)  # no se guarda
        pricing = services.calculate_product_prices(product, get_active_business_config())
        return success_response(data=pricing, message="Preview calculated")


class AdminProductDetailView(APIView):
    """GET/PUT/DELETE /api/v1/admin/catalog/products/{product_id}/."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, product_id):
        product = _get_product(product_id)
        if not product:
            return error_response("Producto no encontrado.", status_code=status.HTTP_404_NOT_FOUND)
        data = ProductSerializer(product, context={"config": get_active_business_config()}).data
        return success_response(data=data, message="Product retrieved")

    def put(self, request, product_id):
        product = _get_product(product_id)
        if not product:
            return error_response("Producto no encontrado.", status_code=status.HTTP_404_NOT_FOUND)
        serializer = ProductSerializer(
            product, data=request.data, partial=True, context={"config": get_active_business_config()}
        )
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)
        serializer.save()
        return success_response(data=serializer.data, message="Product updated")

    def delete(self, request, product_id):
        product = _get_product(product_id)
        if not product:
            return error_response("Producto no encontrado.", status_code=status.HTTP_404_NOT_FOUND)
        product.delete()
        return success_response(message="Product deleted")


class AdminUpcomingSeasonsView(APIView):
    """GET /api/v1/admin/catalog/upcoming/ — fechas comerciales por cercanía."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        return success_response(
            data={
                "lead_days": services.PRODUCTION_LEAD_DAYS,
                "results": services.get_upcoming_seasons(timezone.localdate()),
            },
            message="Upcoming seasons retrieved",
        )




class AdminProductSellView(APIView):
    """POST /api/v1/admin/catalog/products/{product_id}/sell/ — vende piezas de la existencia."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, product_id):
        from .serializers import StockSaleInputSerializer, StockSaleSerializer

        serializer = StockSaleInputSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)
        try:
            sale = services.sell_from_stock(product_id, config=get_active_business_config(), **serializer.validated_data)
        except LookupError as exc:
            return error_response(str(exc), status_code=status.HTTP_404_NOT_FOUND)
        except ValueError as exc:
            return error_response(str(exc))
        return created_response(data=StockSaleSerializer(sale).data, message="Sale recorded")


class AdminStockSaleListView(APIView):
    """GET /api/v1/admin/catalog/sales/ — últimas 20 ventas de existencia."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from .models import StockSale
        from .serializers import StockSaleSerializer

        return success_response(data=StockSaleSerializer(StockSale.objects.all()[:20], many=True).data, message="Sales retrieved")


class AdminStockSaleDetailView(APIView):
    """DELETE /api/v1/admin/catalog/sales/{sale_id}/ — deshace una venta y regresa las piezas."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def delete(self, request, sale_id):
        try:
            services.undo_stock_sale(sale_id)
        except LookupError as exc:
            return error_response(str(exc), status_code=status.HTTP_404_NOT_FOUND)
        return success_response(message="Sale undone")


class AdminMarketCeilingListCreateView(APIView):
    """GET/POST /api/v1/admin/catalog/ceilings/ — techos de mercado registrados."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from .models import MarketCeiling
        from .serializers import MarketCeilingSerializer

        return success_response(data=MarketCeilingSerializer(MarketCeiling.objects.all(), many=True).data, message="Ceilings retrieved")

    def post(self, request):
        from .serializers import MarketCeilingSerializer

        serializer = MarketCeilingSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)
        serializer.save()
        return created_response(data=serializer.data, message="Ceiling created")


class AdminMarketCeilingDetailView(APIView):
    """PUT/DELETE /api/v1/admin/catalog/ceilings/{ceiling_id}/."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def put(self, request, ceiling_id):
        from .models import MarketCeiling
        from .serializers import MarketCeilingSerializer

        ceiling = MarketCeiling.objects.filter(id=ceiling_id).first()
        if not ceiling:
            return error_response("Techo no encontrado.", status_code=status.HTTP_404_NOT_FOUND)
        serializer = MarketCeilingSerializer(ceiling, data=request.data, partial=True)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)
        serializer.save()
        return success_response(data=serializer.data, message="Ceiling updated")

    def delete(self, request, ceiling_id):
        from .models import MarketCeiling

        deleted, _ = MarketCeiling.objects.filter(id=ceiling_id).delete()
        if not deleted:
            return error_response("Techo no encontrado.", status_code=status.HTTP_404_NOT_FOUND)
        return success_response(message="Ceiling deleted")


class AdminExpenseListCreateView(APIView):
    """GET/POST /api/v1/admin/catalog/expenses/ — últimos 100 gastos + resumen de 6 meses."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from django.utils import timezone

        from .models import Expense
        from .serializers import ExpenseSerializer

        return success_response(
            data={
                "expenses": ExpenseSerializer(Expense.objects.all()[:100], many=True).data,
                "summary": services.expense_summary(timezone.localdate()),
            },
            message="Expenses retrieved",
        )

    def post(self, request):
        from .serializers import ExpenseSerializer

        serializer = ExpenseSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)
        serializer.save()
        return created_response(data=serializer.data, message="Expense created")


class AdminExpenseDetailView(APIView):
    """DELETE /api/v1/admin/catalog/expenses/{expense_id}/."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def delete(self, request, expense_id):
        from .models import Expense

        deleted, _ = Expense.objects.filter(id=expense_id).delete()
        if not deleted:
            return error_response("Gasto no encontrado.", status_code=status.HTTP_404_NOT_FOUND)
        return success_response(message="Expense deleted")
