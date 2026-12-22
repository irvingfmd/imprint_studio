"""URLs administrativas de la app catalog."""

from django.urls import path

from .views import (
    AdminProductDetailView,
    AdminProductListCreateView,
    AdminProductPreviewView,
    AdminProductSellView,
    AdminStockSaleDetailView,
    AdminStockSaleListView,
    AdminUpcomingSeasonsView,
)

urlpatterns = [
    # GET/POST /api/v1/admin/catalog/products/
    path("products/", AdminProductListCreateView.as_view(), name="admin-catalog-products"),
    # GET/PUT/DELETE /api/v1/admin/catalog/products/{product_id}/
    path("products/preview/", AdminProductPreviewView.as_view(), name="admin-catalog-product-preview"),
    path("products/<uuid:product_id>/", AdminProductDetailView.as_view(), name="admin-catalog-product-detail"),
    # POST /api/v1/admin/catalog/products/{product_id}/sell/
    path("products/<uuid:product_id>/sell/", AdminProductSellView.as_view(), name="admin-catalog-product-sell"),
    # GET /api/v1/admin/catalog/sales/ · DELETE /api/v1/admin/catalog/sales/{sale_id}/
    path("sales/", AdminStockSaleListView.as_view(), name="admin-catalog-sales"),
    path("sales/<uuid:sale_id>/", AdminStockSaleDetailView.as_view(), name="admin-catalog-sale-detail"),
    # GET /api/v1/admin/catalog/upcoming/
    path("upcoming/", AdminUpcomingSeasonsView.as_view(), name="admin-catalog-upcoming"),
]
