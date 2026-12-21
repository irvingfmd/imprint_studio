"""
Vistas para la app materials.
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.permissions import IsAdmin
from core.responses import created_response, error_response, success_response

from . import selectors, services
from .serializers import (
    BulkDeleteMaterialsSerializer,
    CreateUpdateMaterialSerializer,
    MaterialPriceHistorySerializer,
    MaterialSerializer,
    ToggleColorStockSerializer,
    ToggleMaterialStockSerializer,
)




class AdminMaterialListCreateView(APIView):
    """Lista todos los materiales o crea uno nuevo. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        active_only = request.query_params.get("active_only") == "true"
        in_stock_only = request.query_params.get("in_stock_only") == "true"
        materials = selectors.get_all_materials(active_only=active_only, in_stock_only=in_stock_only)
        serializer = MaterialSerializer(materials, many=True)
        return success_response(
            data={"count": materials.count(), "results": serializer.data},
            message="Materials retrieved",
        )

    def post(self, request):
        serializer = CreateUpdateMaterialSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        material = services.MaterialService.create_material(serializer.validated_data, changed_by=request.user)
        return created_response(
            data=MaterialSerializer(material).data,
            message="Material created",
        )


class AdminMaterialDetailView(APIView):
    """Detalle, edición y eliminación de un material. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, material_id):
        material = selectors.get_material_by_id(str(material_id))
        if not material:
            return error_response("Material not found", status_code=status.HTTP_404_NOT_FOUND)
        return success_response(data=MaterialSerializer(material).data, message="Material retrieved")

    def put(self, request, material_id):
        material = selectors.get_material_by_id(str(material_id))
        if not material:
            return error_response("Material not found", status_code=status.HTTP_404_NOT_FOUND)

        serializer = CreateUpdateMaterialSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        material = services.MaterialService.update_material(material, serializer.validated_data, changed_by=request.user)
        return success_response(data=MaterialSerializer(material).data, message="Material updated")

    def delete(self, request, material_id):
        material = selectors.get_material_by_id(str(material_id))
        if not material:
            return error_response("Material not found", status_code=status.HTTP_404_NOT_FOUND)
        material.delete()
        return success_response(data={}, message="Material deleted")


class AdminBulkDeleteMaterialsView(APIView):
    """Elimina varios materiales a la vez. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        serializer = BulkDeleteMaterialsSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        result = services.MaterialService.delete_materials(
            [str(material_id) for material_id in serializer.validated_data["material_ids"]]
        )
        return success_response(data=result, message="Bulk delete processed")


class AdminMaterialStockView(APIView):
    """Marca el material completo como disponible o agotado. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def patch(self, request, material_id):
        material = selectors.get_material_by_id(str(material_id))
        if not material:
            return error_response("Material not found", status_code=status.HTTP_404_NOT_FOUND)

        serializer = ToggleMaterialStockSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        material = services.MaterialService.set_material_stock(material, serializer.validated_data["in_stock"])
        return success_response(data=MaterialSerializer(material).data, message="Material stock updated")


class AdminMaterialColorStockView(APIView):
    """Marca un color existente como disponible o agotado. Solo admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def patch(self, request, material_id):
        material = selectors.get_material_by_id(str(material_id))
        if not material:
            return error_response("Material not found", status_code=status.HTTP_404_NOT_FOUND)

        serializer = ToggleColorStockSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        try:
            material = services.MaterialService.set_color_stock(
                material,
                serializer.validated_data["name"],
                serializer.validated_data["in_stock"],
            )
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return success_response(data=MaterialSerializer(material).data, message="Color stock updated")


class AdminMaterialPriceHistoryView(APIView):
    """Historial de cambios de price_per_kg de un material. Solo lectura, admin."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, material_id):
        material = selectors.get_material_by_id(str(material_id))
        if not material:
            return error_response("Material not found", status_code=status.HTTP_404_NOT_FOUND)

        history = selectors.get_price_history(str(material_id))
        serializer = MaterialPriceHistorySerializer(history, many=True)
        return success_response(
            data={"count": history.count(), "results": serializer.data},
            message="Price history retrieved",
        )
