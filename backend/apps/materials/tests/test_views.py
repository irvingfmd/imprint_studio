"""Tests de vistas para la app materials."""

from decimal import Decimal

import pytest

from apps.materials.models import Material, MaterialType


ADMIN_URL = "/api/v1/admin/materials/"
PUBLIC_URL = "/api/v1/materials/"


def admin_detail_url(pk):
    return f"/api/v1/admin/materials/{pk}/"


def stock_url(pk):
    return f"/api/v1/admin/materials/{pk}/stock/"


def color_stock_url(pk):
    return f"/api/v1/admin/materials/{pk}/colors/"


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


# ──────────────────────────────────────────────
# PublicMaterialListView
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestPublicMaterialListView:
    def test_lista_materiales_activos(self, auth_client):
        _make_material(is_active=True)
        _make_material(name="Inactivo", is_active=False)
        resp = auth_client.get(PUBLIC_URL)
        assert resp.status_code == 200
        assert resp.data["data"]["count"] == 1

    def test_sin_autenticar_devuelve_401(self, api_client):
        resp = api_client.get(PUBLIC_URL)
        assert resp.status_code == 401


# ──────────────────────────────────────────────
# AdminMaterialListCreateView
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestAdminMaterialListCreateView:
    def test_admin_lista_todos(self, admin_client):
        _make_material(is_active=True)
        _make_material(name="Inactivo", is_active=False)
        resp = admin_client.get(ADMIN_URL)
        assert resp.status_code == 200
        assert resp.data["data"]["count"] == 2

    def test_filtro_active_only(self, admin_client):
        _make_material(is_active=True)
        _make_material(name="Inactivo", is_active=False)
        resp = admin_client.get(ADMIN_URL + "?active_only=true")
        assert resp.data["data"]["count"] == 1

    def test_filtro_in_stock_only(self, admin_client):
        _make_material(in_stock=False)
        _make_material(name="OK", in_stock=True)
        resp = admin_client.get(ADMIN_URL + "?in_stock_only=true")
        assert resp.data["data"]["count"] == 1

    def test_admin_crea_material(self, admin_client):
        payload = {
            "name": "PETG Rojo",
            "material_type": "PETG",
            "price_per_kg": "420.00",
            "available_colors": [{"name": "Rojo", "in_stock": True}],
        }
        resp = admin_client.post(ADMIN_URL, payload, format="json")
        assert resp.status_code == 201
        assert Material.objects.filter(name="PETG Rojo").exists()

    def test_cliente_no_puede_crear(self, auth_client):
        payload = {"name": "X", "material_type": "PLA", "price_per_kg": "100.00"}
        resp = auth_client.post(ADMIN_URL, payload, format="json")
        assert resp.status_code == 403

    def test_payload_invalido_devuelve_400(self, admin_client):
        resp = admin_client.post(ADMIN_URL, {"name": "Sin tipo"}, format="json")
        assert resp.status_code == 400


# ──────────────────────────────────────────────
# AdminMaterialDetailView
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestAdminMaterialDetailView:
    def test_get_devuelve_200(self, admin_client):
        m = _make_material()
        resp = admin_client.get(admin_detail_url(m.id))
        assert resp.status_code == 200
        assert resp.data["data"]["name"] == "PLA Blanco"

    def test_put_actualiza(self, admin_client):
        m = _make_material()
        payload = {"name": "PLA Negro", "material_type": "PLA", "price_per_kg": "360.00"}
        resp = admin_client.put(admin_detail_url(m.id), payload, format="json")
        assert resp.status_code == 200
        m.refresh_from_db()
        assert m.name == "PLA Negro"

    def test_delete_elimina(self, admin_client):
        m = _make_material()
        resp = admin_client.delete(admin_detail_url(m.id))
        assert resp.status_code == 200
        assert not Material.objects.filter(id=m.id).exists()

    def test_inexistente_devuelve_404(self, admin_client):
        import uuid
        resp = admin_client.get(admin_detail_url(uuid.uuid4()))
        assert resp.status_code == 404


# ──────────────────────────────────────────────
# AdminMaterialStockView
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestAdminMaterialStockView:
    def test_marca_agotado(self, admin_client):
        m = _make_material(in_stock=True)
        resp = admin_client.patch(stock_url(m.id), {"in_stock": False}, format="json")
        assert resp.status_code == 200
        m.refresh_from_db()
        assert m.in_stock is False

    def test_marca_disponible(self, admin_client):
        m = _make_material(in_stock=False)
        resp = admin_client.patch(stock_url(m.id), {"in_stock": True}, format="json")
        assert resp.status_code == 200
        m.refresh_from_db()
        assert m.in_stock is True

    def test_material_inexistente_devuelve_404(self, admin_client):
        import uuid
        resp = admin_client.patch(stock_url(uuid.uuid4()), {"in_stock": False}, format="json")
        assert resp.status_code == 404

    def test_cliente_no_puede_marcar(self, auth_client):
        m = _make_material()
        resp = auth_client.patch(stock_url(m.id), {"in_stock": False}, format="json")
        assert resp.status_code == 403


# ──────────────────────────────────────────────
# AdminMaterialColorStockView
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestAdminMaterialColorStockView:
    def _make_material_with_colors(self) -> Material:
        m = _make_material()
        m.available_colors = [
            {"name": "Negro", "in_stock": True},
            {"name": "Blanco", "in_stock": True},
        ]
        m.save(update_fields=["available_colors"])
        return m

    def test_marca_color_agotado(self, admin_client):
        m = self._make_material_with_colors()
        resp = admin_client.patch(color_stock_url(m.id), {"name": "Negro", "in_stock": False}, format="json")
        assert resp.status_code == 200
        m.refresh_from_db()
        negro = next(c for c in m.available_colors if c["name"] == "Negro")
        assert negro["in_stock"] is False

    def test_color_inexistente_devuelve_400(self, admin_client):
        m = self._make_material_with_colors()
        resp = admin_client.patch(color_stock_url(m.id), {"name": "Verde", "in_stock": False}, format="json")
        assert resp.status_code == 400

    def test_material_inexistente_devuelve_404(self, admin_client):
        import uuid
        resp = admin_client.patch(color_stock_url(uuid.uuid4()), {"name": "Negro", "in_stock": False}, format="json")
        assert resp.status_code == 404

    def test_cliente_no_puede_marcar(self, auth_client):
        m = self._make_material_with_colors()
        resp = auth_client.patch(color_stock_url(m.id), {"name": "Negro", "in_stock": False}, format="json")
        assert resp.status_code == 403
