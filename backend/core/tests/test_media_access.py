"""
Tests del acceso protegido a archivos (core/media_access.py, core/media_views.py).
Cubre el bug de seguridad: los archivos locales ya no deben quedar
públicamente accesibles sin pasar por un enlace firmado de corta duración.
"""

import os

import pytest
from django.core import signing
from django.test import RequestFactory

from core.media_access import build_file_download_url, resolve_download_token
from core.media_views import ProtectedMediaDownloadView


class TestBuildFileDownloadUrl:
    def test_external_url_passthrough(self, settings):
        request = RequestFactory().get("/")
        external = "https://cdn.example.com/modelo.stl"
        assert build_file_download_url(external, request) == external

    def test_local_media_path_is_wrapped_in_signed_url(self, settings):
        settings.MEDIA_URL = "/media/"
        request = RequestFactory().get("/")
        local = "/media/orders/abc/file.stl"
        result = build_file_download_url(local, request)
        assert result.startswith("http://testserver/api/v1/media/download/")
        token = result.rsplit("/", 2)[-2]
        assert resolve_download_token(token) == "orders/abc/file.stl"

    def test_path_traversal_in_file_url_is_rejected(self, settings):
        # Un RequestFile de tipo WEB_MODEL/REFERENCE deja que el cliente
        # mande cualquier file_url — no debe poder escapar de MEDIA_ROOT
        # disfrazando la ruta como si fuera propia.
        settings.MEDIA_URL = "/media/"
        request = RequestFactory().get("/")
        malicious = "https://evil.example.com/media/../../../../.env"
        assert build_file_download_url(malicious, request) == malicious

    def test_traversal_with_own_host_is_also_rejected(self, settings):
        # Mismo ataque, pero con el propio dominio como host — el chequeo
        # de host por sí solo no basta, también hay que normalizar la ruta.
        settings.MEDIA_URL = "/media/"
        request = RequestFactory().get("/")
        malicious = f"http://{request.get_host()}/media/../../../../.env"
        assert build_file_download_url(malicious, request) == malicious


class TestResolveDownloadToken:
    def test_tampered_token_raises_bad_signature(self):
        with pytest.raises(signing.BadSignature):
            resolve_download_token("esto-no-es-un-token-valido")


@pytest.mark.django_db
class TestProtectedMediaDownloadView:
    def test_valid_token_serves_file_in_debug(self, settings, tmp_path):
        settings.DEBUG = True
        settings.MEDIA_ROOT = tmp_path
        os.makedirs(tmp_path / "proofs", exist_ok=True)
        (tmp_path / "proofs" / "1.jpg").write_bytes(b"fake-image-bytes")

        token = signing.dumps("proofs/1.jpg", salt="protected-media-download")
        request = RequestFactory().get(f"/media/download/{token}/")
        response = ProtectedMediaDownloadView.as_view()(request, token=token)

        assert response.status_code == 200
        assert b"".join(response.streaming_content) == b"fake-image-bytes"

    def test_valid_token_issues_x_accel_redirect_in_production(self, settings, tmp_path):
        settings.DEBUG = False
        settings.MEDIA_ROOT = tmp_path
        os.makedirs(tmp_path / "proofs", exist_ok=True)
        (tmp_path / "proofs" / "2.jpg").write_bytes(b"otro-comprobante")

        token = signing.dumps("proofs/2.jpg", salt="protected-media-download")
        request = RequestFactory().get(f"/media/download/{token}/")
        response = ProtectedMediaDownloadView.as_view()(request, token=token)

        assert response.status_code == 200
        assert response["X-Accel-Redirect"] == "/protected-media/proofs/2.jpg"

    def test_invalid_token_returns_404(self, settings, tmp_path):
        settings.MEDIA_ROOT = tmp_path
        request = RequestFactory().get("/media/download/token-invalido/")
        response = ProtectedMediaDownloadView.as_view()(request, token="token-invalido")
        assert response.status_code == 404

    def test_token_escaping_media_root_returns_404(self, settings, tmp_path):
        # Defensa en profundidad: aunque _local_media_path ya no deja
        # generar un token así, si un token firmado con "../" llegara a
        # existir (por ejemplo de una versión previa), la vista lo rechaza.
        settings.DEBUG = True
        settings.MEDIA_ROOT = tmp_path / "media"
        os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
        secret_outside = tmp_path / "secret.txt"
        secret_outside.write_text("no deberías poder leer esto")

        token = signing.dumps("../secret.txt", salt="protected-media-download")
        request = RequestFactory().get(f"/media/download/{token}/")
        response = ProtectedMediaDownloadView.as_view()(request, token=token)

        assert response.status_code == 404
