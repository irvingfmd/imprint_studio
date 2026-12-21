"""Pruebas de LocalAdminAuthentication (uso local sin inicio de sesión)."""
import pytest
from rest_framework.test import APIRequestFactory

from apps.authentication.models import User, UserRole
from core.authentication import LocalAdminAuthentication


@pytest.mark.django_db
def test_autentica_como_el_primer_admin_sin_credenciales() -> None:
    User.objects.create_user(phone="+529610000001", first_name="Cliente")
    admin = User.objects.create_user(phone="+529610000002", first_name="Admin", role=UserRole.ADMIN)

    request = APIRequestFactory().get("/")
    user, _ = LocalAdminAuthentication().authenticate(request)

    assert user == admin


@pytest.mark.django_db
def test_sin_admin_no_autentica() -> None:
    User.objects.create_user(phone="+529610000001", first_name="Cliente")

    assert LocalAdminAuthentication().authenticate(APIRequestFactory().get("/")) is None
