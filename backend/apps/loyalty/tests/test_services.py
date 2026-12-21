"""Tests de servicios para la app loyalty."""

from decimal import Decimal

import pytest
from django.utils import timezone

from apps.loyalty.models import DiscountCode, DiscountRedemption, DiscountType
from apps.loyalty.services import (
    LOYALTY_DELIVERED_ORDERS_PER_REWARD,
    LOYALTY_REWARD_PERCENTAGE,
    DiscountService,
    LoyaltyRewardService,
)
from apps.orders.models import Order, OrderStatus, RequestType


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────

def _make_code(
    code="VERANO10",
    discount_type=DiscountType.PERCENTAGE,
    discount_value=Decimal("10.00"),
    min_order_amount=Decimal("0.00"),
    max_uses=None,
    current_uses=0,
    valid_from=None,
    valid_until=None,
    is_active=True,
) -> DiscountCode:
    return DiscountCode.objects.create(
        code=code,
        discount_type=discount_type,
        discount_value=discount_value,
        min_order_amount=min_order_amount,
        max_uses=max_uses,
        current_uses=current_uses,
        valid_from=valid_from or timezone.now() - timezone.timedelta(days=1),
        valid_until=valid_until,
        is_active=is_active,
    )


def _make_order(customer) -> Order:
    return Order.objects.create(
        customer=customer,
        title="Pedido prueba",
        request_type=RequestType.REFERENCE,
        status=OrderStatus.RECEIVED,
        quantity=1,
    )


# ──────────────────────────────────────────────
# validate_code
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestValidateCode:
    def test_codigo_valido_retorna_discount(self):
        code = _make_code()
        result = DiscountService.validate_code("VERANO10", Decimal("500.00"))
        assert result.id == code.id

    def test_codigo_inexistente_lanza_error(self):
        with pytest.raises(ValueError, match="no encontrado"):
            DiscountService.validate_code("NOEXISTE", Decimal("500.00"))

    def test_codigo_inactivo_lanza_error(self):
        _make_code(is_active=False)
        with pytest.raises(ValueError, match="activo"):
            DiscountService.validate_code("VERANO10", Decimal("500.00"))

    def test_codigo_aun_no_vigente_lanza_error(self):
        _make_code(valid_from=timezone.now() + timezone.timedelta(days=1))
        with pytest.raises(ValueError, match="aún no"):
            DiscountService.validate_code("VERANO10", Decimal("500.00"))

    def test_codigo_expirado_lanza_error(self):
        _make_code(valid_until=timezone.now() - timezone.timedelta(hours=1))
        with pytest.raises(ValueError, match="expirado"):
            DiscountService.validate_code("VERANO10", Decimal("500.00"))

    def test_codigo_agotado_lanza_error(self):
        _make_code(max_uses=5, current_uses=5)
        with pytest.raises(ValueError, match="límite de usos"):
            DiscountService.validate_code("VERANO10", Decimal("500.00"))

    def test_monto_menor_al_minimo_lanza_error(self):
        _make_code(min_order_amount=Decimal("1000.00"))
        with pytest.raises(ValueError, match="monto mínimo"):
            DiscountService.validate_code("VERANO10", Decimal("500.00"))

    def test_monto_igual_al_minimo_es_valido(self):
        _make_code(min_order_amount=Decimal("500.00"))
        result = DiscountService.validate_code("VERANO10", Decimal("500.00"))
        assert result is not None

    def test_acepta_codigo_en_minusculas(self):
        _make_code()
        result = DiscountService.validate_code("verano10", Decimal("500.00"))
        assert result.code == "VERANO10"

    def test_max_uses_none_significa_ilimitado(self):
        _make_code(max_uses=None, current_uses=999)
        result = DiscountService.validate_code("VERANO10", Decimal("500.00"))
        assert result is not None


# ──────────────────────────────────────────────
# calculate_discount
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestCalculateDiscount:
    def test_porcentaje_10_sobre_500(self):
        code = _make_code(discount_type=DiscountType.PERCENTAGE, discount_value=Decimal("10.00"))
        result = DiscountService.calculate_discount(code, Decimal("500.00"))
        assert result == Decimal("50.00")

    def test_monto_fijo(self):
        code = _make_code(discount_type=DiscountType.FIXED_AMOUNT, discount_value=Decimal("100.00"))
        result = DiscountService.calculate_discount(code, Decimal("500.00"))
        assert result == Decimal("100.00")

    def test_descuento_no_supera_total(self):
        code = _make_code(discount_type=DiscountType.FIXED_AMOUNT, discount_value=Decimal("9999.00"))
        result = DiscountService.calculate_discount(code, Decimal("200.00"))
        assert result == Decimal("200.00")

    def test_resultado_tiene_dos_decimales(self):
        code = _make_code(discount_type=DiscountType.PERCENTAGE, discount_value=Decimal("33.00"))
        result = DiscountService.calculate_discount(code, Decimal("100.00"))
        assert result == Decimal("33.00")


# ──────────────────────────────────────────────
# apply_discount
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestApplyDiscount:
    def test_aplica_descuento_y_crea_redemption(self, customer):
        _make_code()
        order = _make_order(customer)
        amount = DiscountService.apply_discount("VERANO10", order, customer, Decimal("500.00"))
        assert amount == Decimal("50.00")
        assert DiscountRedemption.objects.filter(order=order).count() == 1

    def test_incrementa_current_uses(self, customer):
        _make_code(current_uses=3)
        order = _make_order(customer)
        DiscountService.apply_discount("VERANO10", order, customer, Decimal("500.00"))
        code = DiscountCode.objects.get(code="VERANO10")
        assert code.current_uses == 4

    def test_guarda_monto_aplicado_en_redemption(self, customer):
        _make_code(discount_type=DiscountType.FIXED_AMOUNT, discount_value=Decimal("150.00"))
        order = _make_order(customer)
        DiscountService.apply_discount("VERANO10", order, customer, Decimal("500.00"))
        redemption = DiscountRedemption.objects.get(order=order)
        assert redemption.discount_applied == Decimal("150.00")

    def test_codigo_invalido_no_crea_redemption(self, customer):
        order = _make_order(customer)
        with pytest.raises(ValueError):
            DiscountService.apply_discount("NOEXISTE", order, customer, Decimal("500.00"))
        assert DiscountRedemption.objects.count() == 0


# ──────────────────────────────────────────────
# Eliminar / activar-desactivar código
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestDeleteDiscountCode:
    def test_elimina_codigo_sin_usos(self):
        code = _make_code(current_uses=0)
        DiscountService.delete_discount_code(code)
        assert not DiscountCode.objects.filter(id=code.id).exists()

    def test_bloquea_si_ya_se_uso(self):
        code = _make_code(current_uses=1)
        with pytest.raises(ValueError):
            DiscountService.delete_discount_code(code)
        assert DiscountCode.objects.filter(id=code.id).exists()


@pytest.mark.django_db
class TestSetActive:
    def test_desactiva(self):
        code = _make_code(is_active=True)
        updated = DiscountService.set_active(code, False)
        assert updated.is_active is False
        code.refresh_from_db()
        assert code.is_active is False

    def test_reactiva(self):
        code = _make_code(is_active=False)
        updated = DiscountService.set_active(code, True)
        assert updated.is_active is True


# ──────────────────────────────────────────────
# Código personal (customer restringido)
# ──────────────────────────────────────────────

@pytest.mark.django_db
class TestPersonalDiscountCode:
    def test_dueno_puede_usar_su_codigo_personal(self, customer):
        _make_code()
        code = DiscountCode.objects.get(code="VERANO10")
        code.customer = customer
        code.save(update_fields=["customer"])

        result = DiscountService.validate_code("VERANO10", Decimal("500.00"), customer=customer)
        assert result.id == code.id

    def test_otro_cliente_no_puede_usar_codigo_ajeno(self, customer, admin_user):
        _make_code()
        code = DiscountCode.objects.get(code="VERANO10")
        code.customer = customer
        code.save(update_fields=["customer"])

        with pytest.raises(ValueError, match="no está disponible"):
            DiscountService.validate_code("VERANO10", Decimal("500.00"), customer=admin_user)

    def test_sin_customer_en_la_llamada_rechaza_codigo_personal(self, customer):
        _make_code()
        code = DiscountCode.objects.get(code="VERANO10")
        code.customer = customer
        code.save(update_fields=["customer"])

        with pytest.raises(ValueError, match="no está disponible"):
            DiscountService.validate_code("VERANO10", Decimal("500.00"))

    def test_codigo_generico_lo_puede_usar_cualquiera(self, customer):
        _make_code()
        result = DiscountService.validate_code("VERANO10", Decimal("500.00"), customer=customer)
        assert result.code == "VERANO10"


# ──────────────────────────────────────────────
# LoyaltyRewardService
# ──────────────────────────────────────────────

def _make_delivered_order(customer, title="Pedido entregado") -> Order:
    return Order.objects.create(
        customer=customer,
        request_type=RequestType.REFERENCE,
        title=title,
        description="Test",
        quantity=1,
        priority="NORMAL",
        status=OrderStatus.DELIVERED,
    )


@pytest.mark.django_db
class TestLoyaltyRewardService:
    def test_no_recompensa_antes_del_multiplo(self, customer):
        for _ in range(LOYALTY_DELIVERED_ORDERS_PER_REWARD - 1):
            _make_delivered_order(customer)

        result = LoyaltyRewardService.check_and_reward_milestone(customer)
        assert result is None
        assert DiscountCode.objects.filter(customer=customer).count() == 0

    def test_recompensa_al_llegar_al_multiplo(self, customer):
        for _ in range(LOYALTY_DELIVERED_ORDERS_PER_REWARD):
            _make_delivered_order(customer)

        result = LoyaltyRewardService.check_and_reward_milestone(customer)
        assert result is not None
        assert result.customer_id == customer.id
        assert result.discount_type == DiscountType.PERCENTAGE
        assert result.discount_value == LOYALTY_REWARD_PERCENTAGE
        assert result.max_uses == 1

    def test_recompensa_de_nuevo_al_doble_del_multiplo(self, customer):
        for _ in range(LOYALTY_DELIVERED_ORDERS_PER_REWARD * 2):
            _make_delivered_order(customer)

        result = LoyaltyRewardService.check_and_reward_milestone(customer)
        assert result is not None

    def test_no_cuenta_pedidos_de_otro_cliente(self, customer, admin_user):
        for _ in range(LOYALTY_DELIVERED_ORDERS_PER_REWARD):
            _make_delivered_order(admin_user)

        result = LoyaltyRewardService.check_and_reward_milestone(customer)
        assert result is None

    def test_no_cuenta_pedidos_eliminados(self, customer):
        for _ in range(LOYALTY_DELIVERED_ORDERS_PER_REWARD):
            order = _make_delivered_order(customer)
        order.is_deleted = True
        order.save(update_fields=["is_deleted"])

        result = LoyaltyRewardService.check_and_reward_milestone(customer)
        assert result is None
