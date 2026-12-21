"""
URLs administrativas de la app materials.
"""

from django.urls import path

from .views import (
    AdminBulkDeleteMaterialsView,
    AdminMaterialColorStockView,
    AdminMaterialDetailView,
    AdminMaterialListCreateView,
    AdminMaterialPriceHistoryView,
    AdminMaterialStockView,
)

urlpatterns = [
    # GET/POST /api/v1/admin/materials/
    path("", AdminMaterialListCreateView.as_view(), name="admin-material-list"),
    # POST /api/v1/admin/materials/bulk-delete/
    path("bulk-delete/", AdminBulkDeleteMaterialsView.as_view(), name="admin-material-bulk-delete"),
    # GET/PUT/DELETE /api/v1/admin/materials/{material_id}/
    path("<uuid:material_id>/", AdminMaterialDetailView.as_view(), name="admin-material-detail"),
    # PATCH /api/v1/admin/materials/{material_id}/stock/
    path("<uuid:material_id>/stock/", AdminMaterialStockView.as_view(), name="admin-material-stock"),
    # PATCH /api/v1/admin/materials/{material_id}/colors/
    path("<uuid:material_id>/colors/", AdminMaterialColorStockView.as_view(), name="admin-material-color-stock"),
    # GET /api/v1/admin/materials/{material_id}/price-history/
    path(
        "<uuid:material_id>/price-history/",
        AdminMaterialPriceHistoryView.as_view(),
        name="admin-material-price-history",
    ),
]
