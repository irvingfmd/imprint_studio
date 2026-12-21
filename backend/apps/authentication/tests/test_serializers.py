"""
Tests de los serializers de authentication.
"""

import pytest

from apps.authentication.serializers import (
    AdminUserSerializer,
    UpdateUserRoleSerializer,
    UserSerializer,
)






@pytest.mark.django_db
class TestUserSerializer:
    def test_cliente_tiene_permissions_de_customer(self, customer):
        data = UserSerializer(customer).data
        assert "permissions" in data
        perms = data["permissions"]
        assert "create_order" in perms
        assert "view_own_orders" in perms
        assert "download_quote_pdf" in perms
        assert "view_all_orders" not in perms
        assert "manage_users" not in perms

    def test_admin_tiene_permissions_de_admin(self, admin_user):
        data = UserSerializer(admin_user).data
        perms = data["permissions"]
        assert "view_all_orders" in perms
        assert "manage_users" in perms
        assert "create_order" not in perms
        assert "view_own_orders" not in perms

    def test_campos_basicos_presentes(self, customer):
        data = UserSerializer(customer).data
        for field in ["id", "phone", "email", "first_name", "last_name", "role", "permissions"]:
            assert field in data

    def test_role_es_string_correcto(self, customer):
        data = UserSerializer(customer).data
        assert data["role"] == "CUSTOMER"


@pytest.mark.django_db
class TestAdminUserSerializer:
    def test_serializa_campos_esperados(self, customer):
        data = AdminUserSerializer(customer).data
        for field in ["id", "phone", "email", "first_name", "last_name", "role", "is_active", "created_at"]:
            assert field in data

    def test_no_expone_password(self, customer):
        data = AdminUserSerializer(customer).data
        assert "password" not in data

    def test_admin_user_role_es_admin(self, admin_user):
        data = AdminUserSerializer(admin_user).data
        assert data["role"] == "ADMIN"


class TestUpdateUserRoleSerializer:
    def test_role_admin_es_valido(self):
        s = UpdateUserRoleSerializer(data={"role": "ADMIN"})
        assert s.is_valid(), s.errors

    def test_role_customer_es_valido(self):
        s = UpdateUserRoleSerializer(data={"role": "CUSTOMER"})
        assert s.is_valid(), s.errors

    def test_role_invalido_falla(self):
        s = UpdateUserRoleSerializer(data={"role": "SUPERADMIN"})
        assert not s.is_valid()
        assert "role" in s.errors

    def test_sin_role_falla(self):
        s = UpdateUserRoleSerializer(data={})
        assert not s.is_valid()
        assert "role" in s.errors
