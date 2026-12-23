"""
Tests de los endpoints de authentication.
Sin endpoint público de registro — los clientes los da de alta el admin
(ver apps/orders/tests/test_views.py::TestAdminOrderCreateView).
"""


import pytest

from apps.authentication.models import User

LOGIN_URL = "/api/v1/auth/login/"
TOKEN_REFRESH_URL = "/api/v1/auth/token/refresh/"
ME_URL = "/api/v1/auth/me/"

ADMIN_USERS_URL = "/api/v1/admin/users/"


def admin_user_detail_url(user_id):
    return f"/api/v1/admin/users/{user_id}/"


def admin_user_role_url(user_id):
    return f"/api/v1/admin/users/{user_id}/role/"


@pytest.mark.django_db
class TestLoginView:
    def test_admin_con_contrasena_correcta_recibe_tokens(self, api_client, admin_user):
        admin_user.set_password("clave-segura-123")
        admin_user.save(update_fields=["password"])
        resp = api_client.post(LOGIN_URL, {"phone": admin_user.phone, "password": "clave-segura-123"}, format="json")
        assert resp.status_code == 200
        assert "access" in resp.data["data"]
        assert "refresh" in resp.data["data"]

    def test_contrasena_incorrecta_devuelve_401(self, api_client, admin_user):
        admin_user.set_password("clave-segura-123")
        admin_user.save(update_fields=["password"])
        resp = api_client.post(LOGIN_URL, {"phone": admin_user.phone, "password": "incorrecta"}, format="json")
        assert resp.status_code == 401

    def test_telefono_inexistente_devuelve_401(self, api_client):
        resp = api_client.post(LOGIN_URL, {"phone": "+529611999999", "password": "lo-que-sea"}, format="json")
        assert resp.status_code == 401

    def test_cliente_sin_password_utilizable_no_puede_entrar(self, api_client, customer):
        # Los clientes se crean con set_unusable_password() — adivinar
        # cualquier cadena nunca debe autenticar.
        resp = api_client.post(LOGIN_URL, {"phone": customer.phone, "password": ""}, format="json")
        assert resp.status_code in (400, 401)

    def test_cliente_con_password_no_puede_entrar_por_no_ser_admin(self, api_client, customer):
        # Si por algún motivo un cliente sí tuviera contraseña utilizable,
        # LoginView igual lo rechaza — es solo para admin.
        customer.set_password("clave-cliente")
        customer.save(update_fields=["password"])
        resp = api_client.post(LOGIN_URL, {"phone": customer.phone, "password": "clave-cliente"}, format="json")
        assert resp.status_code == 401

    def test_falta_password_devuelve_400(self, api_client, admin_user):
        resp = api_client.post(LOGIN_URL, {"phone": admin_user.phone}, format="json")
        assert resp.status_code == 400






@pytest.mark.django_db
class TestTokenRefreshView:
    def test_refresh_token_returns_new_access(self, api_client, customer):
        # Caso 7: refresh token
        from apps.authentication.services import JWTService

        tokens = JWTService().generate_tokens(customer)
        resp = api_client.post(TOKEN_REFRESH_URL, {"refresh": tokens["refresh"]})
        assert resp.status_code == 200
        assert "access" in resp.data

    def test_invalid_refresh_token_returns_401(self, api_client):
        resp = api_client.post(TOKEN_REFRESH_URL, {"refresh": "token.invalido.xxx"})
        assert resp.status_code == 401


@pytest.mark.django_db
class TestMeView:
    def test_authenticated_me_returns_user_data(self, auth_client, customer):
        resp = auth_client.get(ME_URL)
        assert resp.status_code == 200
        assert resp.data["data"]["phone"] == customer.phone
        assert resp.data["data"]["role"] == "CUSTOMER"

    def test_me_incluye_campo_permissions(self, auth_client):
        resp = auth_client.get(ME_URL)
        assert resp.status_code == 200
        assert "permissions" in resp.data["data"]
        assert isinstance(resp.data["data"]["permissions"], list)

    def test_unauthenticated_me_returns_401(self, api_client):
        # Caso 58: sin JWT → 401
        resp = api_client.get(ME_URL)
        assert resp.status_code == 401


@pytest.mark.django_db
class TestAdminReactivateUserView:
    def test_admin_reactiva_usuario_eliminado(self, admin_client, customer):
        customer.is_active = False
        customer.is_deleted = True
        customer.save(update_fields=["is_active", "is_deleted"])

        response = admin_client.put(f"/api/v1/admin/users/{customer.id}/reactivate/")

        assert response.status_code == 200
        assert response.data["data"]["is_active"] is True
        assert response.data["data"]["is_deleted"] is False

    def test_usuario_ya_activo_devuelve_400(self, admin_client, customer):
        assert admin_client.put(f"/api/v1/admin/users/{customer.id}/reactivate/").status_code == 400

    def test_usuario_inexistente_devuelve_404(self, admin_client):
        url = "/api/v1/admin/users/00000000-0000-0000-0000-000000000000/reactivate/"
        assert admin_client.put(url).status_code == 404

    def test_cliente_no_puede_reactivar(self, auth_client, customer):
        assert auth_client.put(f"/api/v1/admin/users/{customer.id}/reactivate/").status_code == 403


class TestAdminListUsersView:
    def test_filtra_por_estado_inactivo_y_muestra_eliminados(self, admin_client, customer, admin_user):
        customer.is_active = False
        customer.is_deleted = True
        customer.save(update_fields=["is_active", "is_deleted"])

        response = admin_client.get(ADMIN_USERS_URL, {"status": "inactive"})

        assert response.status_code == 200
        results = response.data["data"]["results"]
        assert [u["id"] for u in results] == [str(customer.id)]
        assert results[0]["is_deleted"] is True

    def test_filtra_por_estado_activo(self, admin_client, customer, admin_user):
        response = admin_client.get(ADMIN_USERS_URL, {"status": "active"})

        assert response.status_code == 200
        assert all(u["is_active"] for u in response.data["data"]["results"])

    def test_status_invalido_devuelve_400(self, admin_client):
        assert admin_client.get(ADMIN_USERS_URL, {"status": "borrados"}).status_code == 400

    def test_admin_lista_todos_los_usuarios(self, admin_client, customer, admin_user):
        resp = admin_client.get(ADMIN_USERS_URL)
        assert resp.status_code == 200
        assert resp.data["data"]["count"] >= 2

    def test_respuesta_incluye_campos_esperados(self, admin_client, customer):
        resp = admin_client.get(ADMIN_USERS_URL)
        assert resp.status_code == 200
        first = resp.data["data"]["results"][0]
        for field in ["id", "phone", "role", "is_active"]:
            assert field in first

    def test_respuesta_incluye_num_pages(self, admin_client, customer):
        resp = admin_client.get(ADMIN_USERS_URL)
        assert resp.status_code == 200
        assert "num_pages" in resp.data["data"]

    def test_page_size_parametro_funciona(self, admin_client, customer, admin_user):
        resp = admin_client.get(ADMIN_USERS_URL + "?page_size=1")
        assert resp.status_code == 200
        assert len(resp.data["data"]["results"]) == 1
        assert resp.data["data"]["num_pages"] >= 2

    def test_page_size_invalido_devuelve_400(self, admin_client):
        resp = admin_client.get(ADMIN_USERS_URL + "?page_size=abc")
        assert resp.status_code == 400

    def test_page_size_cap_en_100(self, admin_client, customer, admin_user):
        resp = admin_client.get(ADMIN_USERS_URL + "?page_size=9999")
        assert resp.status_code == 200
        # No debe devolver más de 100 resultados por página aunque se pidan más.
        assert len(resp.data["data"]["results"]) <= 100

    def test_cliente_recibe_403(self, auth_client):
        resp = auth_client.get(ADMIN_USERS_URL)
        assert resp.status_code == 403

    def test_sin_token_recibe_401(self, api_client):
        resp = api_client.get(ADMIN_USERS_URL)
        assert resp.status_code == 401

    def test_admin_crea_usuario(self, admin_client):
        resp = admin_client.post(
            ADMIN_USERS_URL,
            {"phone": "+529611000099", "first_name": "Creado", "last_name": "PorAdmin"},
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["data"]["phone"] == "+529611000099"
        assert resp.data["data"]["role"] == "CUSTOMER"

    def test_crear_usuario_telefono_duplicado_devuelve_400(self, admin_client, customer):
        resp = admin_client.post(
            ADMIN_USERS_URL,
            {"phone": customer.phone, "first_name": "Dup"},
            format="json",
        )
        assert resp.status_code == 400

    def test_crear_usuario_con_10_digitos_agrega_el_52(self, admin_client):
        resp = admin_client.post(
            ADMIN_USERS_URL,
            {"phone": "961 100 0099", "first_name": "Nuevo"},
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["data"]["phone"] == "+529611000099"

    def test_crear_usuario_con_telefono_invalido_devuelve_400(self, admin_client):
        resp = admin_client.post(
            ADMIN_USERS_URL,
            {"phone": "96110", "first_name": "Malo"},
            format="json",
        )
        assert resp.status_code == 400
        assert "10 dígitos" in str(resp.data)

    def test_cliente_no_puede_crear_usuario(self, auth_client):
        resp = auth_client.post(
            ADMIN_USERS_URL,
            {"phone": "+529611000098", "first_name": "Intruso"},
            format="json",
        )
        assert resp.status_code == 403


@pytest.mark.django_db
class TestAdminRetrieveUserView:
    def test_admin_obtiene_detalle_de_usuario(self, admin_client, customer):
        resp = admin_client.get(admin_user_detail_url(customer.id))
        assert resp.status_code == 200
        assert resp.data["data"]["phone"] == customer.phone

    def test_usuario_inexistente_devuelve_404(self, admin_client):
        import uuid

        resp = admin_client.get(admin_user_detail_url(uuid.uuid4()))
        assert resp.status_code == 404

    def test_cliente_recibe_403(self, auth_client, customer):
        resp = auth_client.get(admin_user_detail_url(customer.id))
        assert resp.status_code == 403

    def test_sin_token_recibe_401(self, api_client, customer):
        resp = api_client.get(admin_user_detail_url(customer.id))
        assert resp.status_code == 401

    def test_admin_elimina_usuario(self, admin_client, customer):
        resp = admin_client.delete(admin_user_detail_url(customer.id))
        assert resp.status_code == 200
        customer.refresh_from_db()
        assert customer.is_deleted
        assert not customer.is_active

    def test_admin_no_puede_eliminarse_a_si_mismo(self, admin_client, admin_user):
        resp = admin_client.delete(admin_user_detail_url(admin_user.id))
        assert resp.status_code == 400

    def test_usuario_eliminado_ya_no_aparece_en_detalle(self, admin_client, customer):
        admin_client.delete(admin_user_detail_url(customer.id))
        resp = admin_client.get(admin_user_detail_url(customer.id))
        assert resp.status_code == 404

    def test_eliminar_inexistente_devuelve_404(self, admin_client):
        import uuid

        resp = admin_client.delete(admin_user_detail_url(uuid.uuid4()))
        assert resp.status_code == 404

    def test_cliente_no_puede_eliminar_usuario(self, auth_client, customer):
        resp = auth_client.delete(admin_user_detail_url(customer.id))
        assert resp.status_code == 403


BULK_DELETE_USERS_URL = "/api/v1/admin/users/bulk-delete/"


@pytest.mark.django_db
class TestAdminBulkDeleteUsersView:
    def test_elimina_varios_usuarios_a_la_vez(self, admin_client):
        u1 = User.objects.create_user(phone="+529611000040", first_name="Uno")
        u2 = User.objects.create_user(phone="+529611000041", first_name="Dos")
        resp = admin_client.post(
            BULK_DELETE_USERS_URL, {"user_ids": [str(u1.id), str(u2.id)]}, format="json"
        )
        assert resp.status_code == 200
        data = resp.data["data"]
        assert set(data["deleted"]) == {str(u1.id), str(u2.id)}
        assert data["failed"] == []
        u1.refresh_from_db()
        u2.refresh_from_db()
        assert u1.is_deleted and u2.is_deleted

    def test_admin_en_la_lista_falla_los_demas_se_eliminan(self, admin_client, admin_user):
        u1 = User.objects.create_user(phone="+529611000042", first_name="Uno")
        resp = admin_client.post(
            BULK_DELETE_USERS_URL,
            {"user_ids": [str(u1.id), str(admin_user.id)]},
            format="json",
        )
        assert resp.status_code == 200
        data = resp.data["data"]
        assert data["deleted"] == [str(u1.id)]
        assert len(data["failed"]) == 1
        assert data["failed"][0]["id"] == str(admin_user.id)
        admin_user.refresh_from_db()
        assert not admin_user.is_deleted

    def test_id_inexistente_se_reporta_como_fallido(self, admin_client):
        import uuid
        resp = admin_client.post(BULK_DELETE_USERS_URL, {"user_ids": [str(uuid.uuid4())]}, format="json")
        assert resp.status_code == 200
        assert resp.data["data"]["deleted"] == []
        assert len(resp.data["data"]["failed"]) == 1

    def test_lista_vacia_devuelve_400(self, admin_client):
        resp = admin_client.post(BULK_DELETE_USERS_URL, {"user_ids": []}, format="json")
        assert resp.status_code == 400

    def test_cliente_no_puede_usar_el_endpoint(self, auth_client, customer):
        resp = auth_client.post(BULK_DELETE_USERS_URL, {"user_ids": [str(customer.id)]}, format="json")
        assert resp.status_code == 403


@pytest.mark.django_db
class TestAdminUpdateUserRoleView:
    def test_admin_promueve_cliente_a_admin(self, admin_client, customer):
        resp = admin_client.put(
            admin_user_role_url(customer.id),
            {"role": "ADMIN"},
            format="json",
        )
        assert resp.status_code == 200
        customer.refresh_from_db()
        assert customer.role == "ADMIN"
        assert customer.is_staff is True

    def test_admin_degrada_admin_a_cliente(self, admin_client, admin_user):
        # Crear segundo admin para degradar (no al mismo que hace la petición)
        segundo_admin = User.objects.create_user(
            phone="+529611777001",
            first_name="Segundo",
            role="ADMIN",
            is_staff=True,
        )
        resp = admin_client.put(
            admin_user_role_url(segundo_admin.id),
            {"role": "CUSTOMER"},
            format="json",
        )
        assert resp.status_code == 200
        segundo_admin.refresh_from_db()
        assert segundo_admin.role == "CUSTOMER"
        assert segundo_admin.is_staff is False

    def test_respuesta_incluye_datos_actualizados(self, admin_client, customer):
        resp = admin_client.put(
            admin_user_role_url(customer.id),
            {"role": "ADMIN"},
            format="json",
        )
        assert resp.status_code == 200
        assert resp.data["data"]["role"] == "ADMIN"

    def test_rol_invalido_devuelve_400(self, admin_client, customer):
        resp = admin_client.put(
            admin_user_role_url(customer.id),
            {"role": "SUPERUSER"},
            format="json",
        )
        assert resp.status_code == 400

    def test_usuario_inexistente_devuelve_404(self, admin_client):
        import uuid

        resp = admin_client.put(
            admin_user_role_url(uuid.uuid4()),
            {"role": "ADMIN"},
            format="json",
        )
        assert resp.status_code == 404

    def test_cliente_recibe_403(self, auth_client, customer):
        resp = auth_client.put(
            admin_user_role_url(customer.id),
            {"role": "ADMIN"},
            format="json",
        )
        assert resp.status_code == 403

    def test_admin_no_puede_cambiar_su_propio_rol(self, admin_client, admin_user):
        resp = admin_client.put(
            admin_user_role_url(admin_user.id),
            {"role": "CUSTOMER"},
            format="json",
        )
        assert resp.status_code == 400
        admin_user.refresh_from_db()
        assert admin_user.role == "ADMIN"

    def test_sin_token_recibe_401(self, api_client, customer):
        resp = api_client.put(
            admin_user_role_url(customer.id),
            {"role": "ADMIN"},
            format="json",
        )
        assert resp.status_code == 401


def admin_user_payments_url(user_id):
    return f"/api/v1/admin/users/{user_id}/payments/"


@pytest.mark.django_db
class TestAdminCustomerPaymentHistoryView:
    def test_total_paid_excluye_pagos_de_pedidos_eliminados(self, admin_client, customer):
        from decimal import Decimal

        from apps.orders.models import Order, OrderStatus, RequestType
        from apps.payments.models import Payment, PaymentMethod, PaymentStatus, PaymentType

        def _make_order():
            return Order.objects.create(
                customer=customer,
                request_type=RequestType.REFERENCE,
                title="Pedido",
                description="Test",
                quantity=1,
                priority="NORMAL",
                status=OrderStatus.RECEIVED,
            )

        order_real = _make_order()
        Payment.objects.create(
            order=order_real,
            amount=Decimal("100.00"),
            payment_type=PaymentType.DEPOSIT,
            payment_method=PaymentMethod.BANK_TRANSFER,
            payment_status=PaymentStatus.CONFIRMED,
        )

        order_de_prueba = _make_order()
        Payment.objects.create(
            order=order_de_prueba,
            amount=Decimal("5000.00"),
            payment_type=PaymentType.FULL_PAYMENT,
            payment_method=PaymentMethod.BANK_TRANSFER,
            payment_status=PaymentStatus.CONFIRMED,
        )
        order_de_prueba.is_deleted = True
        order_de_prueba.save(update_fields=["is_deleted"])

        resp = admin_client.get(admin_user_payments_url(customer.id))

        assert resp.status_code == 200
        assert Decimal(resp.data["data"]["total_paid"]) == Decimal("100.00")
        assert resp.data["data"]["total_orders"] == 1


@pytest.mark.django_db
def test_ticket_promedio_es_por_pedido_no_por_pago(admin_client, customer) -> None:
    from decimal import Decimal

    from apps.orders.models import Order, OrderStatus, RequestType
    from apps.payments.models import Payment

    order = Order.objects.create(
        customer=customer, request_type=RequestType.REFERENCE, title="Pedido", description="Test",
        quantity=1, priority="NORMAL", status=OrderStatus.RECEIVED,
    )
    for kind in ("DEPOSIT", "BALANCE"):  # anticipo + saldo del mismo pedido
        Payment.objects.create(order=order, amount=Decimal("150.00"), payment_type=kind, payment_method="CASH", payment_status="CONFIRMED")
    data = admin_client.get(admin_user_payments_url(customer.id)).data["data"]
    assert data["total_paid"] == "300.00" and data["total_orders"] == 1
    assert data["average_ticket"] == "300.00"
    assert data["last_payment_at"] is not None
