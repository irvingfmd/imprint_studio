"""Tests de servicios para la app materials."""

from decimal import Decimal

import pytest

from apps.materials.models import Material, MaterialType
from apps.materials.services import MaterialService


def _make_material(
    name="PLA Blanco",
    material_type=MaterialType.PLA,
    price_per_kg=Decimal("350.00"),
    stock_grams=Decimal("1000.00"),
    min_stock_grams=Decimal("200.00"),
    is_active=True,
) -> Material:
    return Material.objects.create(
        name=name,
        material_type=material_type,
        price_per_kg=price_per_kg,
        stock_grams=stock_grams,
        min_stock_grams=min_stock_grams,
        is_active=is_active,
    )


@pytest.mark.django_db
class TestCreateMaterial:
    def test_crea_material_basico(self):
        data = {
            "name": "PETG Negro",
            "material_type": MaterialType.PETG,
            "price_per_kg": Decimal("400.00"),
        }
        m = MaterialService.create_material(data)
        assert m.id is not None
        assert m.name == "PETG Negro"
        assert m.stock_grams == Decimal("0")

    def test_defaults_stock_y_activo(self):
        data = {"name": "ABS", "material_type": MaterialType.ABS, "price_per_kg": Decimal("300.00")}
        m = MaterialService.create_material(data)
        assert m.stock_grams == Decimal("0")
        assert m.min_stock_grams == Decimal("500")
        assert m.is_active is True

    def test_acepta_colores(self):
        data = {
            "name": "TPU",
            "material_type": MaterialType.TPU,
            "price_per_kg": Decimal("500.00"),
            "available_colors": ["Rojo", "Azul"],
        }
        m = MaterialService.create_material(data)
        assert "Rojo" in m.available_colors


@pytest.mark.django_db
class TestUpdateMaterial:
    def test_actualiza_nombre(self):
        m = _make_material()
        MaterialService.update_material(m, {"name": "PLA Nuevo"})
        m.refresh_from_db()
        assert m.name == "PLA Nuevo"

    def test_actualiza_precio(self):
        m = _make_material()
        MaterialService.update_material(m, {"price_per_kg": Decimal("999.00")})
        m.refresh_from_db()
        assert m.price_per_kg == Decimal("999.00")

    def test_desactiva_material(self):
        m = _make_material()
        MaterialService.update_material(m, {"is_active": False})
        m.refresh_from_db()
        assert m.is_active is False


@pytest.mark.django_db
class TestAddStock:
    def test_agrega_gramos(self):
        m = _make_material(stock_grams=Decimal("500.00"))
        MaterialService.add_stock(m, Decimal("250.00"))
        m.refresh_from_db()
        assert m.stock_grams == Decimal("750.00")

    def test_agrega_desde_cero(self):
        m = _make_material(stock_grams=Decimal("0.00"))
        MaterialService.add_stock(m, Decimal("1000.00"))
        m.refresh_from_db()
        assert m.stock_grams == Decimal("1000.00")


@pytest.mark.django_db
class TestDeductStock:
    def test_descuenta_gramos(self):
        m = _make_material(stock_grams=Decimal("500.00"))
        MaterialService.deduct_stock(m, Decimal("200.00"))
        m.refresh_from_db()
        assert m.stock_grams == Decimal("300.00")

    def test_descuento_exacto_del_stock(self):
        m = _make_material(stock_grams=Decimal("500.00"))
        MaterialService.deduct_stock(m, Decimal("500.00"))
        m.refresh_from_db()
        assert m.stock_grams == Decimal("0.00")

    def test_stock_insuficiente_lanza_error(self):
        m = _make_material(stock_grams=Decimal("100.00"))
        with pytest.raises(ValueError, match="insuficiente"):
            MaterialService.deduct_stock(m, Decimal("200.00"))

    def test_stock_insuficiente_no_modifica_bd(self):
        m = _make_material(stock_grams=Decimal("100.00"))
        try:
            MaterialService.deduct_stock(m, Decimal("999.00"))
        except ValueError:
            pass
        m.refresh_from_db()
        assert m.stock_grams == Decimal("100.00")
