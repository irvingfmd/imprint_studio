"""
Endpoint de salud para monitoreo (UptimeRobot y similares).

Sin autenticación a propósito: un monitor externo no tiene credenciales de
la app, y lo único que necesita confirmar es que el proceso responde y
puede hablar con la base de datos — no expone ningún dato del negocio.
"""

from django.db import DatabaseError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.configuration.models import BusinessConfig
from core.responses import error_response, success_response


class HealthCheckView(APIView):
    permission_classes = [AllowAny]

    def get(self, request) -> Response:
        try:
            BusinessConfig.objects.exists()
        except DatabaseError:
            return error_response("Database unreachable", status_code=503)

        return success_response(data={"status": "ok"}, message="Healthy")
