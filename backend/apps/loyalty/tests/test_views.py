"""Tests de vistas para la app loyalty."""

from decimal import Decimal

import pytest
from django.utils import timezone

from apps.loyalty.models import DiscountCode, DiscountType


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────

def _make_code(
    code="PROMO20",
    discount_type=DiscountType.PERCENTAGE,
    discount_value=Decimal("20.00"),
    min_order_amount=Decimal("0.00"),
    max_uses=None,
    is_active=True,
    valid_until=None,
) -> DiscountCode:
    return DiscountCode.objects.create(
        code=code,
        discount_type=discount_type,
        discount_value=discount_value,
        min_order_amount=min_order_amount,
        max_uses=max_uses,
        is_active=is_active,
        valid_from=timezone.now() - timezone.timedelta(days=1),
        valid_until=valid_until,
    )


ADMIN_LIST_URL = "/api/v1/admin/discounts/"


def admin_detail_url(pk):
    return f"/api/v1/admin/discounts/{pk}/"


def redemptions_url(pk):
    return f"/api/v1/admin/discounts/{pk}/redemptions/"


def active_url(pk):
    return f"/api/v1/admin/discounts/{pk}/active/"


BULK_DELETE_URL = "/api/v1/admin/discounts/bulk-delete/"


# ──────────────────────────────────────────────
# ValidateDiscountCodeView
# ──────────────────────────────────────────────



# ──────────────────────────────────────────────
# AdminDiscountListCreateView
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestAdminDiscountListCreateView:
    def test_admin_lista_codigos(self, admin_client):
        _make_code()
        resp = admin_client.get(ADMIN_LIST_URL)
        assert resp.status_code == 200
        assert resp.data["data"]["count"] == 1

    def test_cliente_no_puede_listar(self, auth_client):
        resp = auth_client.get(ADMIN_LIST_URL)
        assert resp.status_code == 403

    def test_admin_crea_codigo(self, admin_client):
        payload = {
            "code": "NUEVO50",
            "discount_type": "FIXED_AMOUNT",
            "discount_value": "50.00",
            "min_order_amount": "0.00",
            "valid_from": (timezone.now() - timezone.timedelta(days=1)).isoformat(),
        }
        resp = admin_client.post(ADMIN_LIST_URL, payload, format="json")
        assert resp.status_code == 201
        assert DiscountCode.objects.filter(code="NUEVO50").exists()

    def test_codigo_duplicado_devuelve_400(self, admin_client):
        _make_code()
        payload = {
            "code": "PROMO20",
            "discount_type": "PERCENTAGE",
            "discount_value": "5.00",
            "valid_from": (timezone.now() - timezone.timedelta(days=1)).isoformat(),
        }
        resp = admin_client.post(ADMIN_LIST_URL, payload, format="json")
        assert resp.status_code == 400

    def test_filtro_active_only(self, admin_client):
        _make_code(code="ACTIVO", is_active=True)
        _make_code(code="INACTIVO", is_active=False)
        resp = admin_client.get(ADMIN_LIST_URL + "?active_only=true")
        assert resp.data["data"]["count"] == 1


# ──────────────────────────────────────────────
# AdminDiscountDetailView
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestAdminDiscountDetailView:
    def test_get_detalle(self, admin_client):
        code = _make_code()
        resp = admin_client.get(admin_detail_url(code.id))
        assert resp.status_code == 200

    def test_delete_elimina_sin_usos(self, admin_client):
        code = _make_code()
        resp = admin_client.delete(admin_detail_url(code.id))
        assert resp.status_code == 200
        assert not DiscountCode.objects.filter(id=code.id).exists()

    def test_delete_bloqueado_si_ya_se_uso(self, admin_client):
        code = _make_code()
        code.current_uses = 1
        code.save(update_fields=["current_uses"])
        resp = admin_client.delete(admin_detail_url(code.id))
        assert resp.status_code == 400
        assert DiscountCode.objects.filter(id=code.id).exists()

    def test_inexistente_devuelve_404(self, admin_client):
        import uuid
        resp = admin_client.get(admin_detail_url(uuid.uuid4()))
        assert resp.status_code == 404


@pytest.mark.django_db
class TestAdminDiscountActiveView:
    def test_desactiva(self, admin_client):
        code = _make_code(is_active=True)
        resp = admin_client.patch(active_url(code.id), {"is_active": False}, format="json")
        assert resp.status_code == 200
        code.refresh_from_db()
        assert not code.is_active

    def test_reactiva(self, admin_client):
        code = _make_code(is_active=False)
        resp = admin_client.patch(active_url(code.id), {"is_active": True}, format="json")
        assert resp.status_code == 200
        code.refresh_from_db()
        assert code.is_active

    def test_inexistente_devuelve_404(self, admin_client):
        import uuid
        resp = admin_client.patch(active_url(uuid.uuid4()), {"is_active": False}, format="json")
        assert resp.status_code == 404


@pytest.mark.django_db
class TestAdminBulkDeleteDiscountCodesView:
    def test_elimina_varios_codigos_a_la_vez(self, admin_client):
        code1 = _make_code(code="UNO")
        code2 = _make_code(code="DOS")
        resp = admin_client.post(
            BULK_DELETE_URL, {"discount_ids": [str(code1.id), str(code2.id)]}, format="json"
        )
        assert resp.status_code == 200
        data = resp.data["data"]
        assert set(data["deleted"]) == {str(code1.id), str(code2.id)}
        assert data["failed"] == []
        assert not DiscountCode.objects.filter(id__in=[code1.id, code2.id]).exists()

    def test_codigo_ya_usado_falla_los_demas_se_eliminan(self, admin_client):
        code_ok = _make_code(code="OK")
        code_usado = _make_code(code="USADO")
        code_usado.current_uses = 1
        code_usado.save(update_fields=["current_uses"])
        resp = admin_client.post(
            BULK_DELETE_URL, {"discount_ids": [str(code_ok.id), str(code_usado.id)]}, format="json"
        )
        assert resp.status_code == 200
        data = resp.data["data"]
        assert data["deleted"] == [str(code_ok.id)]
        assert len(data["failed"]) == 1
        assert data["failed"][0]["id"] == str(code_usado.id)
        assert not DiscountCode.objects.filter(id=code_ok.id).exists()
        assert DiscountCode.objects.filter(id=code_usado.id).exists()

    def test_id_inexistente_se_reporta_como_fallido(self, admin_client):
        import uuid
        resp = admin_client.post(BULK_DELETE_URL, {"discount_ids": [str(uuid.uuid4())]}, format="json")
        assert resp.status_code == 200
        assert resp.data["data"]["deleted"] == []
        assert len(resp.data["data"]["failed"]) == 1

    def test_lista_vacia_devuelve_400(self, admin_client):
        resp = admin_client.post(BULK_DELETE_URL, {"discount_ids": []}, format="json")
        assert resp.status_code == 400

    def test_cliente_no_puede_usar_el_endpoint(self, auth_client):
        code = _make_code()
        resp = auth_client.post(BULK_DELETE_URL, {"discount_ids": [str(code.id)]}, format="json")
        assert resp.status_code == 403


# ──────────────────────────────────────────────
# AdminDiscountRedemptionsView
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestAdminDiscountRedemptionsView:
    def test_lista_redemptions_vacia(self, admin_client):
        code = _make_code()
        resp = admin_client.get(redemptions_url(code.id))
        assert resp.status_code == 200
        assert resp.data["data"]["count"] == 0
