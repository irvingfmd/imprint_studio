from datetime import timedelta

import pytest
from django.utils import timezone

from apps.loyalty.selectors import get_all_discount_codes
from apps.loyalty.tests.test_services import _make_code as make_discount


@pytest.mark.django_db
def test_active_only_excludes_expired_and_scheduled_codes() -> None:
    now = timezone.now()
    make_discount(code="VIGENTE", valid_until=now + timedelta(days=5))
    make_discount(code="SINFIN")
    make_discount(code="NAVIDAD", valid_until=now - timedelta(days=1))
    make_discount(code="FUTURO", valid_from=now + timedelta(days=3))
    make_discount(code="APAGADO", is_active=False)

    active = set(get_all_discount_codes(active_only=True).values_list("code", flat=True))
    every = set(get_all_discount_codes().values_list("code", flat=True))

    assert active == {"VIGENTE", "SINFIN"}
    assert every == {"VIGENTE", "SINFIN", "NAVIDAD", "FUTURO", "APAGADO"}
