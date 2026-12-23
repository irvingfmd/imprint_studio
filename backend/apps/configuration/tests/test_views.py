"""Tests de vistas administrativas de LaborTaskType (categorías de mano de obra)."""

import uuid

import pytest

from apps.configuration.models import LaborTaskType

ADMIN_URL = "/api/v1/admin/labor-task-types/"


def admin_detail_url(pk):
    return f"/api/v1/admin/labor-task-types/{pk}/"


def _make_task_type(name="Post-procesado", display_order=0, is_active=True) -> LaborTaskType:
    return LaborTaskType.objects.create(name=name, display_order=display_order, is_active=is_active)


@pytest.mark.django_db
class TestAdminLaborTaskTypeListCreateView:
    def test_admin_lista_todas(self, admin_client):
        _make_task_type("Post-procesado")
        _make_task_type("Empaque", is_active=False)
        resp = admin_client.get(ADMIN_URL)
        assert resp.status_code == 200
        assert resp.data["data"]["count"] == 2

    def test_filtro_active_only(self, admin_client):
        _make_task_type("Post-procesado")
        _make_task_type("Empaque", is_active=False)
        resp = admin_client.get(ADMIN_URL + "?active_only=true")
        assert resp.data["data"]["count"] == 1

    def test_admin_crea_categoria(self, admin_client):
        payload = {"name": "Soporte al cliente", "display_order": 2}
        resp = admin_client.post(ADMIN_URL, payload, format="json")
        assert resp.status_code == 201
        assert LaborTaskType.objects.filter(name="Soporte al cliente").exists()

    def test_cliente_no_puede_crear(self, auth_client):
        resp = auth_client.post(ADMIN_URL, {"name": "X"}, format="json")
        assert resp.status_code == 403

    def test_sin_autenticar_devuelve_401(self, api_client):
        resp = api_client.get(ADMIN_URL)
        assert resp.status_code == 401

    def test_payload_invalido_devuelve_400(self, admin_client):
        resp = admin_client.post(ADMIN_URL, {}, format="json")
        assert resp.status_code == 400


@pytest.mark.django_db
class TestAdminLaborTaskTypeDetailView:
    def test_get_devuelve_200(self, admin_client):
        t = _make_task_type()
        resp = admin_client.get(admin_detail_url(t.id))
        assert resp.status_code == 200
        assert resp.data["data"]["name"] == "Post-procesado"

    def test_put_actualiza(self, admin_client):
        t = _make_task_type()
        resp = admin_client.put(admin_detail_url(t.id), {"name": "Post-procesado avanzado"}, format="json")
        assert resp.status_code == 200
        t.refresh_from_db()
        assert t.name == "Post-procesado avanzado"

    def test_put_puede_desactivar(self, admin_client):
        t = _make_task_type()
        resp = admin_client.put(admin_detail_url(t.id), {"is_active": False}, format="json")
        assert resp.status_code == 200
        t.refresh_from_db()
        assert t.is_active is False

    def test_delete_elimina(self, admin_client):
        t = _make_task_type()
        resp = admin_client.delete(admin_detail_url(t.id))
        assert resp.status_code == 200
        assert not LaborTaskType.objects.filter(id=t.id).exists()

    def test_inexistente_devuelve_404(self, admin_client):
        resp = admin_client.get(admin_detail_url(uuid.uuid4()))
        assert resp.status_code == 404


@pytest.mark.django_db
def test_minimos_de_rentabilidad_editables(admin_client) -> None:
    from apps.quotes.tests.test_views import _make_config

    _make_config()
    url = "/api/v1/admin/business-config/"
    data = admin_client.get(url).data["data"]
    assert data["min_profit_per_hour"] == "30.00" and data["min_order_amount"] == "100.00"
    data.update(min_profit_per_hour="45", min_order_amount="150")
    assert admin_client.put(url, data, format="json").status_code == 200
    assert admin_client.get(url).data["data"]["min_order_amount"] == "150.00"
    data["min_order_amount"] = "-1"
    assert admin_client.put(url, data, format="json").status_code == 400
