"""
URLs de /api/v1/quotes/: la calculadora pública (/quote) y las acciones sobre una
cotización que usa el panel admin (aceptar, rechazar, PDF).
"""

from django.urls import path

from .views import (
    AcceptQuoteView,
    PublicClientTiersView,
    PublicElectricityRateLookupView,
    PublicEstimatePdfView,
    PublicLaborTaskTypeListView,
    QuotePDFView,
    RejectQuoteView,
)

urlpatterns = [
    # POST /api/v1/quotes/estimate/pdf/
    path("estimate/pdf/", PublicEstimatePdfView.as_view(), name="quote-estimate-pdf"),
    # GET /api/v1/quotes/client-tiers/
    path("client-tiers/", PublicClientTiersView.as_view(), name="quote-public-client-tiers"),
    # GET /api/v1/quotes/labor-task-types/
    path("labor-task-types/", PublicLaborTaskTypeListView.as_view(), name="quote-public-labor-task-types"),
    # GET /api/v1/quotes/electricity-rate-lookup/
    path(
        "electricity-rate-lookup/",
        PublicElectricityRateLookupView.as_view(),
        name="quote-public-electricity-rate-lookup",
    ),
    # PUT /api/v1/quotes/{quote_id}/accept/
    path("<uuid:quote_id>/accept/", AcceptQuoteView.as_view(), name="quote-accept"),
    # PUT /api/v1/quotes/{quote_id}/reject/
    path("<uuid:quote_id>/reject/", RejectQuoteView.as_view(), name="quote-reject"),
    # GET /api/v1/quotes/{quote_id}/pdf/
    path("<uuid:quote_id>/pdf/", QuotePDFView.as_view(), name="quote-pdf"),
]
