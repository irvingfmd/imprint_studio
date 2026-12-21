"""
URLs administrativas de la app orders.
Incluye pedidos, pagos manuales, reembolsos, estado, cancelación, cotizaciones y envíos.
"""

from django.urls import path

from apps.payments.views import AdminManualConfirmationView, AdminOtherPendingPaymentsView, AdminRefundView
from apps.production.views import AdminCancelOrderView, AdminRevertOrderStatusView, AdminUpdateOrderStatusView
from apps.quotes.views import AdminCreateQuoteView
from apps.shipping.views import AdminCreateShipmentView, AdminSetShippingAddressView

from .views import (
    AdminBulkDeleteOrdersView,
    AdminInternalNotesView,
    AdminOrderCreateView,
    AdminOrderDetailView,
    AdminOrderListView,
)

urlpatterns = [
    # GET /api/v1/admin/orders/
    path("", AdminOrderListView.as_view(), name="admin-order-list"),
    # POST /api/v1/admin/orders/create/
    path("create/", AdminOrderCreateView.as_view(), name="admin-order-create"),
    # POST /api/v1/admin/orders/bulk-delete/
    path("bulk-delete/", AdminBulkDeleteOrdersView.as_view(), name="admin-order-bulk-delete"),
    # GET/DELETE /api/v1/admin/orders/{order_id}/
    path("<uuid:order_id>/", AdminOrderDetailView.as_view(), name="admin-order-detail"),
    # PUT /api/v1/admin/orders/{order_id}/status/
    path("<uuid:order_id>/status/", AdminUpdateOrderStatusView.as_view(), name="admin-order-status"),
    # PUT /api/v1/admin/orders/{order_id}/cancel/
    path("<uuid:order_id>/cancel/", AdminCancelOrderView.as_view(), name="admin-order-cancel"),
    # PUT /api/v1/admin/orders/{order_id}/revert/
    path("<uuid:order_id>/revert/", AdminRevertOrderStatusView.as_view(), name="admin-order-revert"),
    # POST /api/v1/admin/orders/{order_id}/quote/
    path("<uuid:order_id>/quote/", AdminCreateQuoteView.as_view(), name="admin-order-quote"),
    # POST /api/v1/admin/orders/{order_id}/shipping-address/
    path(
        "<uuid:order_id>/shipping-address/",
        AdminSetShippingAddressView.as_view(),
        name="admin-order-shipping-address",
    ),
    # POST /api/v1/admin/orders/{order_id}/shipment/
    path("<uuid:order_id>/shipment/", AdminCreateShipmentView.as_view(), name="admin-order-shipment"),
    # POST /api/v1/admin/orders/{order_id}/payments/manual-confirmation/
    path(
        "<uuid:order_id>/payments/manual-confirmation/",
        AdminManualConfirmationView.as_view(),
        name="admin-order-manual-payment",
    ),
    # GET /api/v1/admin/orders/{order_id}/payments/other-pending/
    path(
        "<uuid:order_id>/payments/other-pending/",
        AdminOtherPendingPaymentsView.as_view(),
        name="admin-order-other-pending-payments",
    ),
    # POST /api/v1/admin/orders/{order_id}/refund/
    path("<uuid:order_id>/refund/", AdminRefundView.as_view(), name="admin-order-refund"),
    # GET/POST /api/v1/admin/orders/{order_id}/notes/
    path("<uuid:order_id>/notes/", AdminInternalNotesView.as_view(), name="admin-order-notes"),
]
