"""Tests de servicios para la app materials."""

from decimal import Decimal

import pytest

from apps.materials.models import Material, MaterialPriceHistory, MaterialType
from apps.materials.services import MaterialService


def _make_material(
    name="PLA Blanco",
    material_type=MaterialType.PLA,
    price_per_kg=Decimal("350.00"),
    in_stock=True,
    is_active=True,
) -> Material:
    return Material.objects.create(
        name=name,
        material_type=material_type,
        price_per_kg=price_per_kg,
        in_stock=in_stock,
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

    def test_defaults_in_stock_y_activo(self):
        data = {"name": "ABS", "material_type": MaterialType.ABS, "price_per_kg": Decimal("300.00")}
        m = MaterialService.create_material(data)
        assert m.in_stock is True
        assert m.is_active is True

    def test_acepta_colores(self):
        data = {
            "name": "TPU",
            "material_type": MaterialType.TPU,
            "price_per_kg": Decimal("500.00"),
            "available_colors": [{"name": "Rojo", "in_stock": True}, {"name": "Azul", "in_stock": False}],
        }
        m = MaterialService.create_material(data)
        names = [c["name"] for c in m.available_colors]
        assert "Rojo" in names and "Azul" in names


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
class TestMaterialPriceHistory:
    def test_crear_material_registra_precio_inicial(self):
        data = {"name": "PLA Rojo", "material_type": MaterialType.PLA, "price_per_kg": Decimal("330.00")}
        m = MaterialService.create_material(data)
        history = MaterialPriceHistory.objects.filter(material=m)
        assert history.count() == 1
        assert history.first().price_per_kg == Decimal("330.00")

    def test_cambiar_precio_agrega_renglon_de_historial(self):
        # _make_material crea el Material directo (sin pasar por el
        # servicio), así que no hay renglón semilla de creación — solo el
        # cambio de precio genera uno.
        m = _make_material(price_per_kg=Decimal("330.00"))
        MaterialService.update_material(m, {"price_per_kg": Decimal("360.00")})
        history = MaterialPriceHistory.objects.filter(material=m)
        assert history.count() == 1
        assert history.first().price_per_kg == Decimal("360.00")

    def test_actualizar_sin_cambiar_precio_no_agrega_renglon(self):
        m = _make_material(price_per_kg=Decimal("330.00"))
        MaterialService.update_material(m, {"name": "Nuevo nombre", "price_per_kg": Decimal("330.00")})
        assert MaterialPriceHistory.objects.filter(material=m).count() == 0

    def test_actualizar_otro_campo_sin_incluir_precio_no_agrega_renglon(self):
        m = _make_material(price_per_kg=Decimal("330.00"))
        MaterialService.update_material(m, {"name": "Otro nombre"})
        assert MaterialPriceHistory.objects.filter(material=m).count() == 0

    def test_registra_quien_hizo_el_cambio(self, customer):
        m = _make_material(price_per_kg=Decimal("330.00"))
        MaterialService.update_material(m, {"price_per_kg": Decimal("400.00")}, changed_by=customer)
        entry = MaterialPriceHistory.objects.filter(material=m).latest("created_at")
        assert entry.changed_by_id == customer.id


@pytest.mark.django_db
class TestSetMaterialStock:
    def test_marca_material_como_agotado(self):
        m = _make_material(in_stock=True)
        MaterialService.set_material_stock(m, False)
        m.refresh_from_db()
        assert m.in_stock is False

    def test_marca_material_como_disponible_de_nuevo(self):
        m = _make_material(in_stock=False)
        MaterialService.set_material_stock(m, True)
        m.refresh_from_db()
        assert m.in_stock is True


@pytest.mark.django_db
class TestSetColorStock:
    def _make_material_with_colors(self) -> Material:
        m = _make_material()
        m.available_colors = [
            {"name": "Negro", "in_stock": True},
            {"name": "Blanco", "in_stock": True},
        ]
        m.save(update_fields=["available_colors"])
        return m

    def test_marca_color_como_agotado(self):
        m = self._make_material_with_colors()
        MaterialService.set_color_stock(m, "Negro", False)
        m.refresh_from_db()
        negro = next(c for c in m.available_colors if c["name"] == "Negro")
        assert negro["in_stock"] is False

    def test_no_toca_los_demas_colores(self):
        m = self._make_material_with_colors()
        MaterialService.set_color_stock(m, "Negro", False)
        m.refresh_from_db()
        blanco = next(c for c in m.available_colors if c["name"] == "Blanco")
        assert blanco["in_stock"] is True

    def test_marca_color_como_disponible_de_nuevo(self):
        m = self._make_material_with_colors()
        MaterialService.set_color_stock(m, "Negro", False)
        MaterialService.set_color_stock(m, "Negro", True)
        m.refresh_from_db()
        negro = next(c for c in m.available_colors if c["name"] == "Negro")
        assert negro["in_stock"] is True

    def test_color_inexistente_lanza_error(self):
        m = self._make_material_with_colors()
        with pytest.raises(ValueError, match="no está en la lista"):
            MaterialService.set_color_stock(m, "Verde", False)

    def test_entrada_malformada_no_lanza_keyerror(self):
        """Un elemento sin 'name' (dato heredado/editado a mano) no debe tronar con 500."""
        m = self._make_material_with_colors()
        m.available_colors = [{"in_stock": True}, {"name": "Negro", "in_stock": True}]
        m.save(update_fields=["available_colors"])
        MaterialService.set_color_stock(m, "Negro", False)
        m.refresh_from_db()
        negro = next(c for c in m.available_colors if c.get("name") == "Negro")
        assert negro["in_stock"] is False
