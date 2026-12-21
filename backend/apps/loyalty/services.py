"""
Servicios para la app loyalty.
"""

import secrets
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone

from apps.authentication.models import User
from apps.orders.models import Order, OrderStatus

from .models import DiscountCode, DiscountRedemption, DiscountType

# Regla de negocio confirmada explícitamente con el usuario (no inventada):
# cada N pedidos entregados, se genera un código personal de un solo uso.
LOYALTY_DELIVERED_ORDERS_PER_REWARD = 5
LOYALTY_REWARD_PERCENTAGE = Decimal("10.00")
LOYALTY_REWARD_VALID_DAYS = 90


class DiscountService:
    @staticmethod
    def validate_code(code: str, order_total: Decimal, customer: User | None = None) -> DiscountCode:
        """Valida un código de descuento. Lanza ValueError si no es válido."""
        try:
            discount = DiscountCode.objects.get(code=code.upper())
        except DiscountCode.DoesNotExist:
            raise ValueError("Código de descuento no encontrado.")

        return DiscountService._check_discount(discount, order_total, customer)

    @staticmethod
    def _check_discount(discount: DiscountCode, order_total: Decimal, customer: User | None = None) -> DiscountCode:
        """Aplica las reglas de validez sobre una instancia ya obtenida."""
        if not discount.is_active:
            raise ValueError("Este código de descuento ya no está activo.")

        # Código personal (customer_id no nulo): solo el dueño puede usarlo,
        # así un código filtrado/adivinado no lo canjea alguien más.
        if discount.customer_id and (customer is None or discount.customer_id != customer.id):
            raise ValueError("Este código de descuento no está disponible para tu cuenta.")

        now = timezone.now()
        if now < discount.valid_from:
            raise ValueError("Este código aún no es válido.")
        if discount.valid_until and now > discount.valid_until:
            raise ValueError("Este código de descuento ha expirado.")

        if discount.max_uses is not None and discount.current_uses >= discount.max_uses:
            raise ValueError("Este código ha alcanzado el límite de usos.")

        if order_total < discount.min_order_amount:
            raise ValueError(
                f"El monto mínimo para usar este código es ${discount.min_order_amount}."
            )

        return discount

    @staticmethod
    def calculate_discount(discount_code: DiscountCode, order_total: Decimal) -> Decimal:
        """Calcula el monto a descontar."""
        if discount_code.discount_type == DiscountType.PERCENTAGE:
            amount = order_total * (discount_code.discount_value / Decimal("100"))
        else:
            amount = discount_code.discount_value

        amount = min(amount, order_total)
        return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    @transaction.atomic
    def apply_discount(
        code: str, order: Order, customer: User, order_total: Decimal
    ) -> Decimal:
        """
        Aplica un descuento: valida, crea redemption, incrementa usos.
        Llamado desde QuoteService.accept_quote() cuando el cliente acepta
        su cotización con un código de descuento.
        """
        # select_for_update: dos canjes casi simultáneos del mismo código,
        # cerca del límite de usos, no deben poder pasar ambos la validación
        # y rebasar max_uses.
        try:
            discount = DiscountCode.objects.select_for_update().get(code=code.upper())
        except DiscountCode.DoesNotExist:
            raise ValueError("Código de descuento no encontrado.")
        discount = DiscountService._check_discount(discount, order_total, customer)
        discount_amount = DiscountService.calculate_discount(discount, order_total)

        DiscountRedemption.objects.create(
            discount_code=discount,
            order=order,
            customer=customer,
            discount_applied=discount_amount,
        )

        discount.current_uses += 1
        discount.save(update_fields=["current_uses", "updated_at"])

        return discount_amount

    @staticmethod
    def delete_discount_code(discount: DiscountCode) -> None:
        """
        Elimina el código en definitiva. Bloqueado si ya se usó (tiene
        redenciones) — DiscountRedemption.discount_code es on_delete=RESTRICT
        para no perder el histórico de descuentos aplicados a pedidos reales;
        un código ya usado se desactiva en su lugar, nunca se borra.
        """
        if discount.current_uses > 0:
            raise ValueError(
                "Este código ya fue usado en al menos un pedido — no se puede eliminar, solo desactivar."
            )
        discount.delete()

    @staticmethod
    def set_active(discount: DiscountCode, is_active: bool) -> DiscountCode:
        discount.is_active = is_active
        discount.save(update_fields=["is_active", "updated_at"])
        return discount

    @staticmethod
    def delete_discount_codes(discount_ids: list[str]) -> dict:
        """
        Elimina varios códigos a la vez (selección múltiple en el panel
        admin) — no es una sola transacción: cada código se borra de forma
        independiente con delete_discount_code(), así que si uno falla (ya
        tiene usos, no existe) los demás igual se eliminan. Mismo patrón
        que OrderService.delete_orders().
        """
        deleted: list[str] = []
        failed: list[dict] = []
        for discount_id in discount_ids:
            try:
                discount = DiscountCode.objects.get(pk=discount_id)
            except DiscountCode.DoesNotExist:
                failed.append({"id": str(discount_id), "reason": "Código no encontrado."})
                continue
            try:
                DiscountService.delete_discount_code(discount)
                deleted.append(str(discount_id))
            except ValueError as e:
                failed.append({"id": str(discount_id), "reason": str(e)})
        return {"deleted": deleted, "failed": failed}


class LoyaltyRewardService:
    """
    Recompensa automática por lealtad: cada
    LOYALTY_DELIVERED_ORDERS_PER_REWARD pedidos entregados, genera un
    código personal de LOYALTY_REWARD_PERCENTAGE% para el cliente. Se llama
    desde OrderStatusTransitionService cuando un pedido pasa a DELIVERED.
    """

    @staticmethod
    @transaction.atomic
    def check_and_reward_milestone(customer: User) -> DiscountCode | None:
        """
        Retorna el código nuevo si el cliente justo alcanzó el múltiplo de
        pedidos entregados, o None si no le toca esta vez.
        """
        delivered_count = Order.objects.filter(
            customer=customer, status=OrderStatus.DELIVERED, is_deleted=False
        ).count()

        if delivered_count == 0 or delivered_count % LOYALTY_DELIVERED_ORDERS_PER_REWARD != 0:
            return None

        now = timezone.now()
        code = f"LEALTAD{secrets.token_hex(3).upper()}"
        return DiscountCode.objects.create(
            code=code,
            discount_type=DiscountType.PERCENTAGE,
            discount_value=LOYALTY_REWARD_PERCENTAGE,
            customer=customer,
            max_uses=1,
            valid_from=now,
            valid_until=now + timedelta(days=LOYALTY_REWARD_VALID_DAYS),
            is_active=True,
        )
