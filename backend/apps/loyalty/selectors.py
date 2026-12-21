"""
Selectores para la app loyalty.
"""

from django.db.models import Q, QuerySet
from django.utils import timezone

from .models import DiscountCode, DiscountRedemption




def get_discount_code_by_id(discount_id: str) -> DiscountCode | None:
    try:
        return DiscountCode.objects.get(id=discount_id)
    except DiscountCode.DoesNotExist:
        return None


def get_all_discount_codes(active_only: bool = False) -> QuerySet:
    qs = DiscountCode.objects.all()
    if active_only:
        # Activo = encendido y dentro de su vigencia (un cupón de temporada vencido no cuenta)
        now = timezone.now()
        qs = qs.filter(is_active=True, valid_from__lte=now).filter(
            Q(valid_until__isnull=True) | Q(valid_until__gte=now)
        )
    return qs.order_by("-created_at")


def get_redemptions_for_discount(discount_id: str) -> QuerySet:
    return DiscountRedemption.objects.filter(discount_code_id=discount_id).select_related(
        "customer", "order"
    ).order_by("-redeemed_at")


