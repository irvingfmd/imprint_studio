"""
Router principal de la API v1.

Agrupa todas las rutas por módulo siguiendo la especificación
documentada en 04-api-specification.md.
"""

from django.urls import include, path

from core.health_views import HealthCheckView
from core.media_views import ProtectedMediaDownloadView

urlpatterns = [
    # Salud del servicio, sin autenticar — para monitoreo (UptimeRobot, etc.)
    path("health/", HealthCheckView.as_view(), name="health-check"),
    # Descarga protegida de archivos subidos (ver core/media_access.py)
    path(
        "media/download/<str:token>/",
        ProtectedMediaDownloadView.as_view(),
        name="protected-media-download",
    ),
    # Autenticación
    path("auth/", include("apps.authentication.urls")),
    # Pedidos (clientes)
    path("orders/", include("apps.orders.urls")),
    # Cotizaciones (clientes)
    path("quotes/", include("apps.quotes.urls")),
    # Pagos (clientes)
    path("payments/", include("apps.payments.urls")),
    # Direcciones de envío (clientes)
    path("shipping-addresses/", include("apps.shipping.urls")),
    # Envíos (clientes — lectura)
    path("shipments/", include("apps.shipping.shipment_urls")),
    # Instrucciones de pago (público autenticado)
    path("payment-instructions/", include("apps.configuration.urls")),
    # FAQ (público)
    path("faq/", include("apps.faq.urls")),
    # Materiales (público autenticado)
    path("materials/", include("apps.materials.urls")),
    # Descuentos (clientes)
    path("discounts/", include("apps.loyalty.urls")),
    # Rutas administrativas
    path("admin/", include("config.admin_router")),
]
