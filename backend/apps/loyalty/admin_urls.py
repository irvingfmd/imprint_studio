"""URLs administrativas de la app loyalty."""

from django.urls import path

from .views import (
    AdminBulkDeleteDiscountCodesView,
    AdminDiscountActiveView,
    AdminDiscountDetailView,
    AdminDiscountListCreateView,
    AdminDiscountRedemptionsView,
)

urlpatterns = [
    path("", AdminDiscountListCreateView.as_view(), name="admin-discount-list"),
    path("bulk-delete/", AdminBulkDeleteDiscountCodesView.as_view(), name="admin-discount-bulk-delete"),
    path("<uuid:discount_id>/", AdminDiscountDetailView.as_view(), name="admin-discount-detail"),
    path(
        "<uuid:discount_id>/redemptions/",
        AdminDiscountRedemptionsView.as_view(),
        name="admin-discount-redemptions",
    ),
    path("<uuid:discount_id>/active/", AdminDiscountActiveView.as_view(), name="admin-discount-active"),
]
