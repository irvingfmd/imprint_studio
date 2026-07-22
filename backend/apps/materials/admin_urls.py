"""
URLs administrativas de la app materials.
"""

from django.urls import path

from .views import (
    AdminMaterialColorStockView,
    AdminMaterialDetailView,
    AdminMaterialListCreateView,
    AdminMaterialStockView,
)

urlpatterns = [
    # GET/POST /api/v1/admin/materials/
    path("", AdminMaterialListCreateView.as_view(), name="admin-material-list"),
    # GET/PUT/DELETE /api/v1/admin/materials/{material_id}/
    path("<uuid:material_id>/", AdminMaterialDetailView.as_view(), name="admin-material-detail"),
    # PATCH /api/v1/admin/materials/{material_id}/stock/
    path("<uuid:material_id>/stock/", AdminMaterialStockView.as_view(), name="admin-material-stock"),
    # PATCH /api/v1/admin/materials/{material_id}/colors/
    path("<uuid:material_id>/colors/", AdminMaterialColorStockView.as_view(), name="admin-material-color-stock"),
]
