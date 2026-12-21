"""
Vistas para la app loyalty.
"""


from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.permissions import IsAdmin
from core.responses import created_response, error_response, success_response

from . import selectors, services
from .serializers import (
    BulkDeleteDiscountCodesSerializer,
    CreateDiscountCodeSerializer,
    DiscountCodeSerializer,
    DiscountRedemptionSerializer,
    SetDiscountCodeActiveSerializer,
)


# --- Vistas para clientes ---




# --- Vistas administrativas ---


class AdminDiscountListCreateView(APIView):
    """Lista y crea códigos de descuento. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        active_only = request.query_params.get("active_only", "").lower() == "true"
        codes = selectors.get_all_discount_codes(active_only=active_only)
        serializer = DiscountCodeSerializer(codes, many=True)
        return success_response(
            data={"count": codes.count(), "results": serializer.data},
            message="Discount codes retrieved",
        )

    def post(self, request):
        serializer = CreateDiscountCodeSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        from .models import DiscountCode

        if DiscountCode.objects.filter(code=serializer.validated_data["code"]).exists():
            return error_response(
                "Ya existe un código con ese nombre.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        code = DiscountCode.objects.create(**serializer.validated_data)
        return created_response(
            data=DiscountCodeSerializer(code).data,
            message="Discount code created",
        )


class AdminDiscountDetailView(APIView):
    """Detalle, edición y eliminación de un código de descuento. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, discount_id):
        code = selectors.get_discount_code_by_id(str(discount_id))
        if not code:
            return error_response("Discount code not found", status_code=status.HTTP_404_NOT_FOUND)
        return success_response(data=DiscountCodeSerializer(code).data, message="Discount code retrieved")

    def put(self, request, discount_id):
        code = selectors.get_discount_code_by_id(str(discount_id))
        if not code:
            return error_response("Discount code not found", status_code=status.HTTP_404_NOT_FOUND)

        serializer = CreateDiscountCodeSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        data = serializer.validated_data
        for field, value in data.items():
            setattr(code, field, value)
        code.save()

        return success_response(data=DiscountCodeSerializer(code).data, message="Discount code updated")

    def delete(self, request, discount_id):
        code = selectors.get_discount_code_by_id(str(discount_id))
        if not code:
            return error_response("Discount code not found", status_code=status.HTTP_404_NOT_FOUND)

        try:
            services.DiscountService.delete_discount_code(code)
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)
        return success_response(data={}, message="Discount code deleted")


class AdminDiscountActiveView(APIView):
    """Activa o desactiva un código de descuento sin eliminarlo. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def patch(self, request, discount_id):
        code = selectors.get_discount_code_by_id(str(discount_id))
        if not code:
            return error_response("Discount code not found", status_code=status.HTTP_404_NOT_FOUND)

        serializer = SetDiscountCodeActiveSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        code = services.DiscountService.set_active(code, serializer.validated_data["is_active"])
        return success_response(data=DiscountCodeSerializer(code).data, message="Discount code active status updated")


class AdminBulkDeleteDiscountCodesView(APIView):
    """Elimina varios códigos de descuento a la vez. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        serializer = BulkDeleteDiscountCodesSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        result = services.DiscountService.delete_discount_codes(
            [str(discount_id) for discount_id in serializer.validated_data["discount_ids"]]
        )
        return success_response(data=result, message="Bulk delete processed")


class AdminDiscountRedemptionsView(APIView):
    """Lista las redenciones de un código de descuento. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, discount_id):
        code = selectors.get_discount_code_by_id(str(discount_id))
        if not code:
            return error_response("Discount code not found", status_code=status.HTTP_404_NOT_FOUND)

        redemptions = selectors.get_redemptions_for_discount(str(discount_id))
        serializer = DiscountRedemptionSerializer(redemptions, many=True)
        return success_response(
            data={"count": redemptions.count(), "results": serializer.data},
            message="Redemptions retrieved",
        )
