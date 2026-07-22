"""
URLs de la app quotes para clientes.
"""

from django.urls import path

from .views import (
    AcceptQuoteView,
    PublicElectricityRateLookupView,
    PublicEstimatePdfView,
    PublicLaborTaskTypeListView,
    PublicManualEstimateView,
    PublicPrinterListView,
    PublicQuoteEstimateView,
    QuoteDetailView,
    QuotePDFView,
    QuoteSnapshotView,
    RejectQuoteView,
)

urlpatterns = [
    # POST /api/v1/quotes/estimate/
    path("estimate/", PublicQuoteEstimateView.as_view(), name="quote-estimate"),
    # POST /api/v1/quotes/estimate/manual/
    path("estimate/manual/", PublicManualEstimateView.as_view(), name="quote-estimate-manual"),
    # POST /api/v1/quotes/estimate/pdf/
    path("estimate/pdf/", PublicEstimatePdfView.as_view(), name="quote-estimate-pdf"),
    # GET /api/v1/quotes/printers/
    path("printers/", PublicPrinterListView.as_view(), name="quote-public-printers"),
    # GET /api/v1/quotes/labor-task-types/
    path("labor-task-types/", PublicLaborTaskTypeListView.as_view(), name="quote-public-labor-task-types"),
    # GET /api/v1/quotes/electricity-rate-lookup/
    path(
        "electricity-rate-lookup/",
        PublicElectricityRateLookupView.as_view(),
        name="quote-public-electricity-rate-lookup",
    ),
    # GET /api/v1/quotes/{quote_id}/
    path("<uuid:quote_id>/", QuoteDetailView.as_view(), name="quote-detail"),
    # PUT /api/v1/quotes/{quote_id}/accept/
    path("<uuid:quote_id>/accept/", AcceptQuoteView.as_view(), name="quote-accept"),
    # PUT /api/v1/quotes/{quote_id}/reject/
    path("<uuid:quote_id>/reject/", RejectQuoteView.as_view(), name="quote-reject"),
    # GET /api/v1/quotes/{quote_id}/snapshot/
    path("<uuid:quote_id>/snapshot/", QuoteSnapshotView.as_view(), name="quote-snapshot"),
    # GET /api/v1/quotes/{quote_id}/pdf/
    path("<uuid:quote_id>/pdf/", QuotePDFView.as_view(), name="quote-pdf"),
]
