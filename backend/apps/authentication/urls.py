"""
URLs de la app authentication.

Documentadas en 04-api-specification.md bajo /api/v1/auth/
"""

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from apps.authentication.views import LoginView, LogoutView, MeView

urlpatterns = [
    # Login (admin — contraseña). Solo aplica con LOCAL_NO_LOGIN=False (despliegue).
    path("login/", LoginView.as_view(), name="auth-login"),
    # JWT
    path("token/refresh/", TokenRefreshView.as_view(), name="auth-token-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    # Usuario autenticado
    path("me/", MeView.as_view(), name="auth-me"),
]
