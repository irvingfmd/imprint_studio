"""
Tests de los serializers de orders.
"""

from apps.orders.serializers import (
    CancelOrderSerializer,
    RequestFileUploadSerializer,
)




class TestCancelOrderSerializer:
    def test_reason_required(self):
        s = CancelOrderSerializer(data={})
        assert not s.is_valid()
        assert "reason" in s.errors

    def test_reason_valid(self):
        s = CancelOrderSerializer(data={"reason": "Cambié de opinión"})
        assert s.is_valid(), s.errors


class TestRequestFileUploadSerializer:
    def test_valid_data(self):
        s = RequestFileUploadSerializer(
            data={
                "file_url": "https://cdn.test/model.stl",
                "file_type": "STL",
                "original_filename": "model.stl",
                "mime_type": "model/stl",
                "file_size_bytes": 102400,
            }
        )
        assert s.is_valid(), s.errors

    def test_zero_file_size_is_invalid(self):
        s = RequestFileUploadSerializer(
            data={
                "file_url": "https://cdn.test/a.jpg",
                "file_type": "IMAGE",
                "original_filename": "a.jpg",
                "mime_type": "image/jpeg",
                "file_size_bytes": 0,
            }
        )
        assert not s.is_valid()
        assert "file_size_bytes" in s.errors

    def test_web_model_solo_requiere_url_y_nombre(self):
        s = RequestFileUploadSerializer(
            data={
                "file_url": "https://makerworld.com/models/12345",
                "file_type": "WEB_MODEL",
                "original_filename": "Yoda Mini.html",
            }
        )
        assert s.is_valid(), s.errors
        assert s.validated_data["mime_type"] == "text/uri-list"
        assert s.validated_data["file_size_bytes"] == 0

    def test_web_model_con_url_invalida_es_rechazado(self):
        s = RequestFileUploadSerializer(
            data={
                "file_url": "no-es-una-url",
                "file_type": "WEB_MODEL",
                "original_filename": "modelo.html",
            }
        )
        assert not s.is_valid()
        assert "file_url" in s.errors

    def test_invalid_file_type_is_rejected(self):
        # Caso 17: tipo de archivo no permitido
        s = RequestFileUploadSerializer(
            data={
                "file_url": "https://cdn.test/virus.exe",
                "file_type": "EXE",
                "original_filename": "virus.exe",
                "mime_type": "application/octet-stream",
                "file_size_bytes": 1024,
            }
        )
        assert not s.is_valid()
        assert "file_type" in s.errors
