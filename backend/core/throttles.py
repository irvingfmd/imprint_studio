"""
Throttle classes para endpoints sensibles.
Configuradas en settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"].
En modo DEBUG el throttle se desactiva para facilitar el desarrollo.
"""

from django.conf import settings
from rest_framework.throttling import AnonRateThrottle






class LoginThrottle(AnonRateThrottle):
    """Máximo 10 intentos de login con contraseña por hora por IP."""

    scope = "login"

    def allow_request(self, request, view):
        if settings.DEBUG:
            return True
        return super().allow_request(request, view)


class QuoteEstimateThrottle(AnonRateThrottle):
    """Máximo 20 cotizaciones exprés (con procesamiento de STL) por hora por IP."""

    scope = "quote_estimate"

    def allow_request(self, request, view):
        if settings.DEBUG:
            return True
        return super().allow_request(request, view)


