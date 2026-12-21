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


