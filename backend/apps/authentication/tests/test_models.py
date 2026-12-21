"""
Tests del modelo User y OTPCode.
Casos del plan: estructura de campos, propiedades, constraints.
"""


import pytest

from apps.authentication.models import User, UserRole


@pytest.mark.django_db
class TestUserModel:
    def test_create_user_defaults(self):
        user = User.objects.create_user(
            phone="+529611111111",
            first_name="Ana",
        )
        assert user.role == UserRole.CUSTOMER
        assert user.is_active is True
        assert user.is_staff is False
        assert user.is_deleted is False
        assert user.email is None

    def test_is_admin_property(self):
        user = User(role=UserRole.ADMIN)
        assert user.is_admin is True
        assert user.is_customer is False

    def test_is_customer_property(self):
        user = User(role=UserRole.CUSTOMER)
        assert user.is_customer is True
        assert user.is_admin is False

    def test_str_representation(self):
        user = User(first_name="Ana", phone="+529611111111")
        assert "Ana" in str(user)
        assert "+529611111111" in str(user)

    def test_phone_is_unique(self, db):
        User.objects.create_user(phone="+529611111112", first_name="A")
        with pytest.raises(Exception):
            User.objects.create_user(phone="+529611111112", first_name="B")

    def test_email_is_unique(self, db):
        User.objects.create_user(phone="+529611111113", first_name="A", email="dup@test.com")
        with pytest.raises(Exception):
            User.objects.create_user(phone="+529611111114", first_name="B", email="dup@test.com")

    def test_email_is_optional(self, db):
        user = User.objects.create_user(phone="+529611111115", first_name="A")
        assert user.email is None


