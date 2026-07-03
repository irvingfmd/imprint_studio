"""Tests de vistas para la app loyalty."""

from decimal import Decimal

import pytest
from django.urls import reverse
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


VALIDATE_URL = "/api/v1/discounts/validate/"
ADMIN_LIST_URL = "/api/v1/admin/discounts/"


def admin_detail_url(pk):
    return f"/api/v1/admin/discounts/{pk}/"


def redemptions_url(pk):
    return f"/api/v1/admin/discounts/{pk}/redemptions/"


# ──────────────────────────────────────────────
# ValidateDiscountCodeView
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestValidateDiscountCodeView:
    def test_codigo_valido_devuelve_200(self, auth_client):
        _make_code()
        resp = auth_client.post(VALIDATE_URL, {"code": "PROMO20", "order_total": "500.00"}, format="json")
        assert resp.status_code == 200
        assert resp.data["data"]["code"] == "PROMO20"

    def test_sin_autenticar_devuelve_401(self, api_client):
        resp = api_client.post(VALIDATE_URL, {"code": "X", "order_total": "100.00"}, format="json")
        assert resp.status_code == 401

    def test_codigo_inexistente_devuelve_400(self, auth_client):
        resp = auth_client.post(VALIDATE_URL, {"code": "NOEXISTE", "order_total": "500.00"}, format="json")
        assert resp.status_code == 400

    def test_monto_menor_al_minimo_devuelve_400(self, auth_client):
        _make_code(min_order_amount=Decimal("1000.00"))
        resp = auth_client.post(VALIDATE_URL, {"code": "PROMO20", "order_total": "500.00"}, format="json")
        assert resp.status_code == 400

    def test_sin_order_total_devuelve_400(self, auth_client):
        _make_code()
        resp = auth_client.post(VALIDATE_URL, {"code": "PROMO20"}, format="json")
        assert resp.status_code == 400

    def test_codigo_expirado_devuelve_400(self, auth_client):
        _make_code(valid_until=timezone.now() - timezone.timedelta(hours=1))
        resp = auth_client.post(VALIDATE_URL, {"code": "PROMO20", "order_total": "500.00"}, format="json")
        assert resp.status_code == 400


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

    def test_delete_desactiva(self, admin_client):
        code = _make_code()
        resp = admin_client.delete(admin_detail_url(code.id))
        assert resp.status_code == 200
        code.refresh_from_db()
        assert not code.is_active

    def test_inexistente_devuelve_404(self, admin_client):
        import uuid
        resp = admin_client.get(admin_detail_url(uuid.uuid4()))
        assert resp.status_code == 404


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
