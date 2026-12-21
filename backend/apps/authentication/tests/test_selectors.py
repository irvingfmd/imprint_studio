"""
Tests de los selectores de authentication.
"""

import pytest

from apps.authentication.models import User
from apps.authentication.selectors import get_all_users, get_user_by_id


@pytest.mark.django_db
class TestGetAllUsers:
    def test_retorna_todos_los_usuarios_activos(self, customer, admin_user):
        users = get_all_users()
        ids = list(users.values_list("id", flat=True))
        assert customer.id in ids
        assert admin_user.id in ids

    def test_no_retorna_usuarios_eliminados(self, customer):
        customer.is_deleted = True
        customer.save(update_fields=["is_deleted"])
        users = get_all_users()
        assert customer.id not in list(users.values_list("id", flat=True))

    def test_retorna_queryset_ordenado_por_fecha_de_creacion(self, db):
        u1 = User.objects.create_user(phone="+529611800001", first_name="Primero")
        u2 = User.objects.create_user(phone="+529611800002", first_name="Segundo")
        ids = list(get_all_users().values_list("id", flat=True))
        assert ids.index(u1.id) < ids.index(u2.id)

    def test_sin_usuarios_retorna_queryset_vacio(self, db):
        assert get_all_users().count() == 0

    def test_busca_por_nombre(self, db):
        u1 = User.objects.create_user(phone="+529611800003", first_name="María", last_name="López")
        u2 = User.objects.create_user(phone="+529611800004", first_name="Juan", last_name="Pérez")
        ids = list(get_all_users(search="maría").values_list("id", flat=True))
        assert ids == [u1.id]
        ids = list(get_all_users(search="lópez").values_list("id", flat=True))
        assert ids == [u1.id]
        assert u2.id not in ids

    def test_filtro_activos_excluye_inactivos_y_eliminados(self, db):
        activo = User.objects.create_user(phone="+529611800010", first_name="Activo")
        User.objects.create_user(phone="+529611800011", first_name="Inactivo", is_active=False)
        User.objects.create_user(phone="+529611800012", first_name="Eliminado", is_active=False, is_deleted=True)
        assert list(get_all_users(status="active").values_list("id", flat=True)) == [activo.id]

    def test_filtro_inactivos_incluye_eliminados(self, db):
        User.objects.create_user(phone="+529611800013", first_name="Activo")
        inactivo = User.objects.create_user(phone="+529611800014", first_name="Inactivo", is_active=False)
        eliminado = User.objects.create_user(phone="+529611800015", first_name="Eliminado", is_active=False, is_deleted=True)
        ids = set(get_all_users(status="inactive").values_list("id", flat=True))
        assert ids == {inactivo.id, eliminado.id}

    def test_busca_por_telefono(self, db):
        u1 = User.objects.create_user(phone="+529611800005", first_name="Ana")
        ids = list(get_all_users(search="9611800005").values_list("id", flat=True))
        assert ids == [u1.id]


@pytest.mark.django_db
class TestGetUserById:
    def test_retorna_usuario_existente(self, customer):
        result = get_user_by_id(str(customer.id))
        assert result is not None
        assert result.id == customer.id

    def test_retorna_none_si_no_existe(self, db):
        import uuid

        result = get_user_by_id(str(uuid.uuid4()))
        assert result is None

    def test_retorna_none_si_usuario_eliminado(self, customer):
        customer.is_deleted = True
        customer.save(update_fields=["is_deleted"])
        result = get_user_by_id(str(customer.id))
        assert result is None

    def test_retorna_usuario_admin(self, admin_user):
        result = get_user_by_id(str(admin_user.id))
        assert result is not None
        assert result.is_admin
