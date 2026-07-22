"""
Acceso protegido a archivos subidos (comprobantes de pago, STL, imágenes).

Los archivos locales viven bajo MEDIA_ROOT pero nginx no expone /media/
públicamente en producción (ver docs/deployment/10-vps-setup-guide.md).
Para verlos, primero se valida el permiso (dueño del pedido/pago o admin)
en la vista que serializa los datos, y ahí se emite un enlace de descarga
firmado y de corta duración. Ese enlace no requiere el header Authorization
(así funciona en <a href> / <img src>), pero expira rápido y solo sirve
para ese archivo.
"""

import posixpath
from urllib.parse import urlparse

from django.conf import settings
from django.core import signing
from django.urls import reverse

_SALT = "protected-media-download"
_MAX_AGE_SECONDS = 600  # 10 minutos — mismo criterio que el TTL del OTP


def build_file_download_url(file_url: str, request) -> str:
    """
    Si `file_url` apunta a un archivo local (bajo MEDIA_URL), retorna un
    enlace de descarga firmado de corta duración. Si es una URL externa
    (enlace web del cliente, storage de terceros), se retorna sin cambios.
    """
    relative_path = _local_media_path(file_url, request)
    if relative_path is None:
        return file_url

    token = signing.dumps(relative_path, salt=_SALT)
    return request.build_absolute_uri(reverse("protected-media-download", args=[token]))


def resolve_download_token(token: str) -> str:
    """
    Retorna la ruta relativa (bajo MEDIA_ROOT) codificada en el token.
    Lanza signing.BadSignature si el token es inválido o expiró.
    """
    return signing.loads(token, salt=_SALT, max_age=_MAX_AGE_SECONDS)


def _local_media_path(file_url: str, request) -> str | None:
    """
    Extrae la ruta relativa si `file_url` apunta a un archivo local propio,
    si no, None.

    `file_url` puede venir directo de un cliente (ej. RequestFile de tipo
    WEB_MODEL/REFERENCE, validado solo como URL bien formada) — nunca hay
    que confiar en que su "path" es realmente relativo a MEDIA_ROOT. Se
    exige que el host coincida con el de la petición actual (o que la URL
    sea relativa, sin host) y se normaliza la ruta para rechazar cualquier
    intento de escape tipo "/media/../../../.env".
    """
    parsed = urlparse(file_url)
    if parsed.netloc and parsed.netloc != request.get_host():
        return None

    media_url = settings.MEDIA_URL
    if not parsed.path.startswith(media_url):
        return None

    relative_path = parsed.path[len(media_url) :]
    normalized = posixpath.normpath(relative_path)
    if normalized.startswith("..") or normalized.startswith("/") or normalized == ".":
        return None
    return normalized
