"""Tests de vistas para la app materials."""

from decimal import Decimal

import pytest

from apps.materials.models import Material, MaterialType


ADMIN_URL = "/api/v1/admin/materials/"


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
# AdminBulkDeleteMaterialsView
# ──────────────────────────────────────────────

BULK_DELETE_URL = "/api/v1/admin/materials/bulk-delete/"


@pytest.mark.django_db
class TestAdminBulkDeleteMaterialsView:
    def test_elimina_varios_materiales_a_la_vez(self, admin_client):
        m1 = _make_material(name="Uno")
        m2 = _make_material(name="Dos")
        resp = admin_client.post(BULK_DELETE_URL, {"material_ids": [str(m1.id), str(m2.id)]}, format="json")
        assert resp.status_code == 200
        data = resp.data["data"]
        assert set(data["deleted"]) == {str(m1.id), str(m2.id)}
        assert data["failed"] == []
        assert not Material.objects.filter(id__in=[m1.id, m2.id]).exists()

    def test_id_inexistente_se_reporta_como_fallido(self, admin_client):
        import uuid
        resp = admin_client.post(BULK_DELETE_URL, {"material_ids": [str(uuid.uuid4())]}, format="json")
        assert resp.status_code == 200
        assert resp.data["data"]["deleted"] == []
        assert len(resp.data["data"]["failed"]) == 1

    def test_lista_vacia_devuelve_400(self, admin_client):
        resp = admin_client.post(BULK_DELETE_URL, {"material_ids": []}, format="json")
        assert resp.status_code == 400

    def test_cliente_no_puede_usar_el_endpoint(self, auth_client):
        m = _make_material()
        resp = auth_client.post(BULK_DELETE_URL, {"material_ids": [str(m.id)]}, format="json")
        assert resp.status_code == 403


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


# ──────────────────────────────────────────────
# AdminMaterialPriceHistoryView
# ──────────────────────────────────────────────

def price_history_url(pk):
    return f"/api/v1/admin/materials/{pk}/price-history/"


@pytest.mark.django_db
class TestAdminMaterialPriceHistoryView:
    def test_admin_ve_historial_de_precio(self, admin_client):
        resp = admin_client.post(
            ADMIN_URL,
            {"name": "PLA Rojo", "material_type": "PLA", "price_per_kg": "330.00"},
            format="json",
        )
        material_id = resp.data["data"]["id"]

        admin_client.put(
            admin_detail_url(material_id),
            {"name": "PLA Rojo", "material_type": "PLA", "price_per_kg": "360.00"},
            format="json",
        )

        resp = admin_client.get(price_history_url(material_id))
        assert resp.status_code == 200
        assert resp.data["data"]["count"] == 2
        prices = [row["price_per_kg"] for row in resp.data["data"]["results"]]
        assert "360.00" in prices and "330.00" in prices

    def test_material_inexistente_devuelve_404(self, admin_client):
        import uuid
        resp = admin_client.get(price_history_url(uuid.uuid4()))
        assert resp.status_code == 404

    def test_cliente_no_admin_recibe_403(self, auth_client):
        m = _make_material()
        resp = auth_client.get(price_history_url(m.id))
        assert resp.status_code == 403

    def test_sin_token_devuelve_401(self, api_client):
        m = _make_material()
        resp = api_client.get(price_history_url(m.id))
        assert resp.status_code == 401
