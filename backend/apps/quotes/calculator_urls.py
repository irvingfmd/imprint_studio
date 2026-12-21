"""
URLs del módulo calculadora.
"""

from django.urls import path

from .views import AdminParseSlicedFileView, AdminQuickQuotePdfView, CalculatorView

urlpatterns = [
    # POST /api/v1/admin/calculator/calculate/
    path("calculate/", CalculatorView.as_view(), name="admin-calculator"),
    # POST /api/v1/admin/calculator/quick-quote-pdf/?copy=client
    path("quick-quote-pdf/", AdminQuickQuotePdfView.as_view(), name="admin-quick-quote-pdf"),
    # POST /api/v1/admin/calculator/parse-3mf/  (multipart "file", .gcode.3mf)
    path("parse-3mf/", AdminParseSlicedFileView.as_view(), name="admin-parse-3mf"),
]
