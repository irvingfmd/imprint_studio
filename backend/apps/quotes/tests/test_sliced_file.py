"""Pruebas del lector de archivos laminados de Bambu Studio (.gcode.3mf)."""

import io
import zipfile
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.quotes.services import parse_sliced_3mf

PARSE_URL = "/api/v1/admin/calculator/parse-3mf/"

SLICE_INFO = b"""<?xml version="1.0" encoding="UTF-8"?>
<config>
  <plate>
    <metadata key="index" value="1"/>
    <metadata key="prediction" value="52319"/>
    <metadata key="weight" value="210.13"/>
    <object identify_id="1" name="a.stl" skipped="false" />
    <object identify_id="2" name="b.stl" skipped="false" />
    <object identify_id="3" name="c.stl" skipped="false" />
    <object identify_id="4" name="d.stl" skipped="false" />
  </plate>
  <plate>
    <metadata key="index" value="2"/>
    <metadata key="prediction" value="0"/>
    <metadata key="weight" value="0"/>
  </plate>
</config>"""


def _make_3mf(slice_info: bytes | None = SLICE_INFO) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("3D/3dmodel.model", "<model/>")
        if slice_info is not None:
            z.writestr("Metadata/slice_info.config", slice_info)
    return buf.getvalue()


class TestParse3mf:
    def test_lee_placas_y_divide_por_pieza(self):
        plates = parse_sliced_3mf(io.BytesIO(_make_3mf()))
        assert len(plates) == 1  # la placa vacía se descarta
        p = plates[0]
        assert p["pieces"] == 4
        assert p["grams_total"] == Decimal("210.13")
        assert p["grams_per_piece"] == Decimal("52.53")
        assert p["hours_per_piece"] == Decimal("3.633")

    def test_archivo_sin_laminar(self):
        with pytest.raises(ValueError, match="no está laminado"):
            parse_sliced_3mf(io.BytesIO(_make_3mf(slice_info=None)))

    def test_archivo_que_no_es_zip(self):
        with pytest.raises(ValueError, match="dañado"):
            parse_sliced_3mf(io.BytesIO(b"no soy un zip"))


@pytest.mark.django_db
class TestParse3mfView:
    def test_subir_gcode_3mf(self, admin_client):
        upload = SimpleUploadedFile("Baubles.gcode.3mf", _make_3mf(), content_type="application/octet-stream")
        resp = admin_client.post(PARSE_URL, {"file": upload}, format="multipart")
        assert resp.status_code == 200
        assert resp.data["data"]["plates"][0]["pieces"] == 4

    def test_subir_archivo_que_no_es_3mf(self, admin_client):
        upload = SimpleUploadedFile("modelo.stl", b"solid", content_type="application/octet-stream")
        assert admin_client.post(PARSE_URL, {"file": upload}, format="multipart").status_code == 400

    def test_cliente_no_tiene_acceso(self, auth_client):
        upload = SimpleUploadedFile("Baubles.gcode.3mf", _make_3mf(), content_type="application/octet-stream")
        assert auth_client.post(PARSE_URL, {"file": upload}, format="multipart").status_code == 403


def test_parse_sliced_3mf_reports_colors_used() -> None:
    """Cada placa trae los colores con filamento usado (para saber si hace falta pintar)."""
    import io
    import zipfile


    xml = """<config><plate>
      <metadata key="index" value="1"/><metadata key="prediction" value="3600"/><metadata key="weight" value="20"/>
      <object name="Gato"/>
      <filament id="1" color="#ffffff" used_g="15"/><filament id="2" color="#000000" used_g="5"/>
      <filament id="3" color="#ff0000" used_g="0"/>
    </plate></config>"""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("Metadata/slice_info.config", xml)
    buffer.seek(0)
    assert parse_sliced_3mf(buffer)[0]["colors"] == ["#000000", "#FFFFFF"]


def test_parse_sliced_3mf_reports_supports() -> None:
    info = SLICE_INFO.replace(
        b'<metadata key="weight" value="210.13"/>',
        b'<metadata key="weight" value="210.13"/>\n    <metadata key="support_used" value="true"/>',
    )
    assert parse_sliced_3mf(io.BytesIO(_make_3mf(info)))[0]["has_supports"] is True
    assert parse_sliced_3mf(io.BytesIO(_make_3mf()))[0]["has_supports"] is False
