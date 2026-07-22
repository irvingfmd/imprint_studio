"""
Vista de descarga protegida para archivos bajo MEDIA_ROOT.
"""

import mimetypes
import os

from django.conf import settings
from django.core import signing
from django.http import FileResponse, Http404, HttpResponse
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from core.media_access import resolve_download_token


class ProtectedMediaDownloadView(APIView):
    """
    Canjea un token de descarga firmado por el archivo real.

    El permiso ya se validó cuando se emitió el token (build_file_download_url
    solo se llama desde vistas que ya verificaron dueño/admin) — esta vista
    solo confirma que el token es válido y no ha expirado.

    En producción, nginx sirve el archivo vía X-Accel-Redirect (bloque
    `internal` que nunca es accesible directamente). En desarrollo, sin
    nginx de por medio, se sirve el archivo directamente.
    """

    permission_classes = [AllowAny]

    def get(self, request, token: str) -> HttpResponse:
        try:
            relative_path = resolve_download_token(token)
        except signing.BadSignature:
            raise Http404("Enlace de descarga inválido o expirado.")

        media_root = os.path.realpath(settings.MEDIA_ROOT)
        full_path = os.path.realpath(os.path.join(media_root, relative_path.lstrip("/")))
        # Defensa en profundidad: aunque _local_media_path ya normaliza y
        # rechaza "..", se vuelve a confirmar aquí que la ruta resuelta no
        # se escapó de MEDIA_ROOT antes de abrir el archivo.
        if os.path.commonpath([full_path, media_root]) != media_root:
            raise Http404("Enlace de descarga inválido.")
        if not os.path.isfile(full_path):
            raise Http404("Archivo no encontrado.")

        content_type = mimetypes.guess_type(full_path)[0] or "application/octet-stream"

        if settings.DEBUG:
            return FileResponse(open(full_path, "rb"), content_type=content_type)

        response = HttpResponse(content_type=content_type)
        response["X-Accel-Redirect"] = f"/protected-media/{relative_path.lstrip('/')}"
        return response
