"""
Tests de RegisterService, OTPService y JWTService.
Casos del plan: 1-7 (registro, OTP, JWT).
"""


import pytest

from apps.authentication.models import User, UserRole
from apps.authentication.services import AdminUserService, JWTService, RegisterService


@pytest.mark.django_db
class TestRegisterService:
    def test_valid_registration_creates_user(self):
        # Caso 1: registro correcto
        user = RegisterService().register(
            {
                "phone": "+529611000010",
                "first_name": "Prueba",
                "last_name": "Usuario",
                "email": "prueba@test.com",
            }
        )
        assert User.objects.filter(phone="+529611000010").exists()
        assert user.role == "CUSTOMER"
        assert user.is_active is True

    def test_registration_without_email(self):
        user = RegisterService().register(
            {
                "phone": "+529611000011",
                "first_name": "SinEmail",
            }
        )
        assert user.email is None

    def test_registration_assigns_customer_role(self):
        user = RegisterService().register(
            {
                "phone": "+529611000012",
                "first_name": "Rol",
            }
        )
        assert user.is_customer is True
        assert user.is_admin is False

    def test_duplicate_phone_returns_existing_user_without_error(self, customer):
        # Evita user enumeration: no lanza excepción, retorna la cuenta existente.
        count_before = User.objects.count()
        user = RegisterService().register(
            {
                "phone": customer.phone,
                "first_name": "Otro",
            }
        )
        assert user.id == customer.id
        assert User.objects.count() == count_before

    def test_duplicate_email_registers_without_email(self, customer):
        # El email ya pertenece a otra cuenta — se registra sin él en vez
        # de revelar qué correos existen.
        user = RegisterService().register(
            {
                "phone": "+529611000013",
                "first_name": "OtroEmail",
                "email": customer.email,
            }
        )
        assert user.email is None


@pytest.mark.django_db
class TestAdminUserService:
    def test_crea_usuario_cliente_por_default(self):
        user = AdminUserService.create_user(
            {"phone": "+529611000030", "first_name": "Nuevo", "last_name": "Cliente"}
        )
        assert user.role == UserRole.CUSTOMER
        assert not user.is_staff

    def test_crea_usuario_admin(self):
        user = AdminUserService.create_user(
            {"phone": "+529611000031", "first_name": "Nuevo", "role": UserRole.ADMIN}
        )
        assert user.role == UserRole.ADMIN
        assert user.is_staff

    def test_telefono_duplicado_lanza_error(self, customer):
        with pytest.raises(ValueError):
            AdminUserService.create_user({"phone": customer.phone, "first_name": "Dup"})

    def test_telefono_de_usuario_eliminado_lo_reactiva(self, customer, admin_user):
        AdminUserService.delete_user(customer, requesting_user=admin_user)

        user = AdminUserService.create_user(
            {"phone": customer.phone, "first_name": "Frida", "last_name": "Nueva"}
        )

        assert user.pk == customer.pk  # misma cuenta, conserva su historial
        assert user.is_active and not user.is_deleted and user.deleted_at is None
        assert user.last_name == "Nueva"

    def test_reactivar_con_su_propio_correo_no_choca(self, customer, admin_user):
        AdminUserService.delete_user(customer, requesting_user=admin_user)

        user = AdminUserService.create_user(
            {"phone": customer.phone, "first_name": "Otra", "email": customer.email}
        )

        assert user.pk == customer.pk

    def test_correo_de_otro_usuario_eliminado_lanza_error_claro(self, customer, admin_user):
        AdminUserService.delete_user(customer, requesting_user=admin_user)

        with pytest.raises(ValueError, match="eliminado"):
            AdminUserService.create_user(
                {"phone": "+529611000033", "first_name": "Dup", "email": customer.email}
            )

    def test_reactiva_usuario_eliminado(self, customer, admin_user):
        AdminUserService.delete_user(customer, requesting_user=admin_user)

        user = AdminUserService.reactivate_user(str(customer.pk))

        assert user.is_active and not user.is_deleted and user.deleted_at is None

    def test_reactivar_usuario_ya_activo_lanza_error(self, customer):
        with pytest.raises(ValueError, match="ya está activo"):
            AdminUserService.reactivate_user(str(customer.pk))

    def test_reactivar_usuario_inexistente_lanza_error(self, db):
        with pytest.raises(LookupError):
            AdminUserService.reactivate_user("00000000-0000-0000-0000-000000000000")

    def test_correo_duplicado_lanza_error(self, customer):
        with pytest.raises(ValueError):
            AdminUserService.create_user(
                {"phone": "+529611000032", "first_name": "Dup", "email": customer.email}
            )

    def test_elimina_usuario_logicamente(self, customer, admin_user):
        AdminUserService.delete_user(customer, requesting_user=admin_user)
        customer.refresh_from_db()
        assert customer.is_deleted
        assert not customer.is_active
        assert customer.deleted_at is not None

    def test_no_puede_eliminarse_a_si_mismo(self, admin_user):
        with pytest.raises(ValueError):
            AdminUserService.delete_user(admin_user, requesting_user=admin_user)


@pytest.mark.django_db
class TestOTPService:
    def _create_user(self, phone: str = "+529611000020") -> User:
        return User.objects.create_user(phone=phone, first_name="Test")











@pytest.mark.django_db
class TestJWTService:
    def test_generates_access_and_refresh_token(self, customer):
        # Caso 7: refresh token
        tokens = JWTService().generate_tokens(customer)
        assert "access" in tokens
        assert "refresh" in tokens
        assert len(tokens["access"]) > 20
        assert len(tokens["refresh"]) > 20
