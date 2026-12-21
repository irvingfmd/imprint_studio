"""
URLs de /api/v1/orders/ que sigue usando el panel admin (archivos, historial de
estados y reseña). El portal de cliente se eliminó el 2026-10-16 y sus rutas
(crear/ver/cancelar/repetir pedido, eventos, cotizaciones y pagos del cliente)
se borraron el 2026-11-18.
"""

from django.urls import include, path

from apps.production.views import ProductionHistoryListView

from .views import OrderFileListUploadView

urlpatterns = [
    # GET /api/v1/orders/{order_id}/files/  POST /api/v1/orders/{order_id}/files/
    path("<uuid:order_id>/files/", OrderFileListUploadView.as_view(), name="order-files"),
    # GET /api/v1/orders/{order_id}/production-history/
    path(
        "<uuid:order_id>/production-history/",
        ProductionHistoryListView.as_view(),
        name="order-production-history",
    ),
    # GET/POST /api/v1/orders/{order_id}/review/
    path("<uuid:order_id>/review/", include("apps.reviews.urls")),
]
