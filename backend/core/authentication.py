"""Autenticación para uso local sin inicio de sesión (LOCAL_NO_LOGIN)."""
from typing import Optional

from rest_framework.authentication import BaseAuthentication
from rest_framework.request import Request

from apps.authentication.models import User, UserRole


class LocalAdminAuthentication(BaseAuthentication):
    """Autentica toda petición como el primer admin activo, sin credenciales.

    Solo se registra cuando LOCAL_NO_LOGIN=True, y settings.py exige DEBUG=True
    para que nunca quede activa en producción.
    """

    def authenticate(self, request: Request) -> Optional[tuple[User, None]]:
        admin = (
            User.objects.filter(role=UserRole.ADMIN, is_active=True, is_deleted=False)
            .order_by("created_at")
            .first()
        )
        return (admin, None) if admin else None
