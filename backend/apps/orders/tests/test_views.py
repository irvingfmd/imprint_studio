"""
Tests de los endpoints de orders.
Casos del plan: 8-13, 58, 60, 61.
"""


import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.orders.models import Order, OrderStatus, RequestType
from apps.orders.services import OrderService

ORDERS_URL = "/api/v1/orders/"
ADMIN_ORDERS_URL = "/api/v1/admin/orders/"
DASHBOARD_URL = "/api/v1/admin/dashboard/"


def order_url(order_id):
    return f"/api/v1/orders/{order_id}/"


def cancel_url(order_id):
    return f"/api/v1/orders/{order_id}/cancel/"


def files_url(order_id):
    return f"/api/v1/orders/{order_id}/files/"


def _make_order_via_service(customer, request_type=RequestType.REFERENCE, **kwargs) -> Order:
    data = dict(
        request_type=request_type,
        title="Yoda",
        description="Escala pequeña",
        quantity=1,
    )
    data.update(kwargs)
    return OrderService.create_order(customer, data)








@pytest.mark.django_db
class TestOrderFileListUpload:
    def test_list_files_own_order(self, auth_client, customer):
        order = _make_order_via_service(customer)
        resp = auth_client.get(files_url(order.id))
        assert resp.status_code == 200

    def test_list_files_foreign_order_returns_403(self, auth_client, admin_user):
        foreign_order = _make_order_via_service(admin_user)
        resp = auth_client.get(files_url(foreign_order.id))
        assert resp.status_code == 403

    def test_upload_valid_file(self, auth_client, customer):
        order = _make_order_via_service(customer)
        resp = auth_client.post(
            files_url(order.id),
            {
                "file_url": "https://cdn.test/modelo.stl",
                "file_type": "STL",
                "original_filename": "pieza.stl",
                "mime_type": "model/stl",
                "file_size_bytes": 204800,
            },
        )
        assert resp.status_code == 201

    def test_upload_web_model_link(self, auth_client, customer):
        order = _make_order_via_service(customer, request_type=RequestType.WEB_MODEL)
        resp = auth_client.post(
            files_url(order.id),
            {
                "file_url": "https://makerworld.com/models/12345",
                "file_type": "WEB_MODEL",
                "original_filename": "Yoda Mini",
            },
        )
        assert resp.status_code == 201

    def test_upload_actual_stl_bytes_is_rejected(self, auth_client, customer):
        """
        Decisión del usuario (2026-10-16, uso personal): el servidor ya no
        guarda el archivo 3D real — solo referencias por URL externa (ver
        test_upload_valid_file). Una subida multipart real de un .stl debe
        rechazarse aunque el tipo de pedido sea PRINTABLE_FILE.
        """
        order = _make_order_via_service(customer, request_type=RequestType.PRINTABLE_FILE)
        stl_file = SimpleUploadedFile("pieza.stl", b"fake stl content", content_type="model/stl")
        resp = auth_client.post(files_url(order.id), {"file": stl_file, "file_type": "STL"}, format="multipart")
        assert resp.status_code == 400

    def test_upload_actual_image_bytes_still_allowed(self, auth_client, customer):
        order = _make_order_via_service(customer)
        image_file = SimpleUploadedFile("foto.jpg", b"fake jpg content", content_type="image/jpeg")
        resp = auth_client.post(files_url(order.id), {"file": image_file, "file_type": "REFERENCE"}, format="multipart")
        assert resp.status_code == 201

    def test_upload_file_to_foreign_order_returns_403(self, auth_client, admin_user):
        foreign_order = _make_order_via_service(admin_user)
        resp = auth_client.post(
            files_url(foreign_order.id),
            {
                "file_url": "https://cdn.test/a.jpg",
                "file_type": "IMAGE",
                "original_filename": "img.jpg",
                "mime_type": "image/jpeg",
                "file_size_bytes": 1024,
            },
        )
        assert resp.status_code == 403

@pytest.mark.django_db
class TestAdminOrderList:
    def test_admin_sees_all_orders(self, admin_client, customer):
        # Caso 61 inverso: admin SÍ puede
        _make_order_via_service(customer)
        _make_order_via_service(customer)
        resp = admin_client.get(ADMIN_ORDERS_URL)
        assert resp.status_code == 200
        assert resp.data["data"]["count"] == 2

    def test_customer_at_admin_endpoint_returns_403(self, auth_client):
        # Caso 61: cliente accede a admin → 403
        resp = auth_client.get(ADMIN_ORDERS_URL)
        assert resp.status_code == 403

    def test_unauthenticated_returns_401(self, api_client):
        resp = api_client.get(ADMIN_ORDERS_URL)
        assert resp.status_code == 401

    def test_status_filter_works(self, admin_client, customer):
        _make_order_via_service(customer)
        Order.objects.filter(customer=customer).update(status=OrderStatus.PRINTING)
        resp = admin_client.get(f"{ADMIN_ORDERS_URL}?status=PRINTING")
        assert resp.data["data"]["count"] == 1


@pytest.mark.django_db
class TestAdminOrderListPaginacion:
    def test_respuesta_incluye_num_pages(self, admin_client, customer):
        _make_order_via_service(customer)
        resp = admin_client.get(ADMIN_ORDERS_URL)
        assert resp.status_code == 200
        assert "num_pages" in resp.data["data"]

    def test_page_size_limita_resultados(self, admin_client, customer):
        _make_order_via_service(customer)
        _make_order_via_service(customer)
        resp = admin_client.get(ADMIN_ORDERS_URL + "?page_size=1")
        assert resp.status_code == 200
        assert len(resp.data["data"]["results"]) == 1
        assert resp.data["data"]["num_pages"] >= 2

    def test_page_size_invalido_devuelve_400(self, admin_client):
        resp = admin_client.get(ADMIN_ORDERS_URL + "?page_size=abc")
        assert resp.status_code == 400


@pytest.mark.django_db
class TestAdminOrderDetailActiveQuote:
    def test_detalle_incluye_active_quote_cuando_existe(self, admin_client, customer, admin_user):
        from decimal import Decimal

        from apps.quotes.models import Quote

        order = _make_order_via_service(customer)
        Quote.objects.create(
            order=order,
            created_by=admin_user,
            weight_grams=Decimal("200"),
            print_time_hours=Decimal("5"),
            material_cost=Decimal("50"),
            energy_cost=Decimal("10"),
            labor_cost=Decimal("30"),
            post_processing_cost=Decimal("0"),
            packaging_cost=Decimal("5"),
            risk_cost=Decimal("5"),
            shipping_cost=Decimal("0"),
            subtotal=Decimal("100"),
            profit_amount=Decimal("20"),
            discount_amount=Decimal("0"),
            total_price=Decimal("120"),
        )
        resp = admin_client.get(f"{ADMIN_ORDERS_URL}{order.id}/")
        assert resp.status_code == 200
        assert resp.data["data"]["active_quote"] is not None
        assert "total_price" in resp.data["data"]["active_quote"]
        assert "quote_status" in resp.data["data"]["active_quote"]

    def test_detalle_active_quote_es_none_sin_cotizacion(self, admin_client, customer):
        order = _make_order_via_service(customer)
        resp = admin_client.get(f"{ADMIN_ORDERS_URL}{order.id}/")
        assert resp.status_code == 200
        assert resp.data["data"]["active_quote"] is None

    def test_cliente_no_accede_a_detalle_admin(self, auth_client, customer):
        order = _make_order_via_service(customer)
        resp = auth_client.get(f"{ADMIN_ORDERS_URL}{order.id}/")
        assert resp.status_code == 403


@pytest.mark.django_db
class TestAdminDeleteOrderView:
    def test_admin_elimina_pedido_de_prueba(self, admin_client, customer):
        order = _make_order_via_service(customer)
        resp = admin_client.delete(f"{ADMIN_ORDERS_URL}{order.id}/")
        assert resp.status_code == 200

        order.refresh_from_db()
        assert order.is_deleted is True
        assert order.deleted_at is not None

    def test_pedido_eliminado_no_aparece_en_detalle(self, admin_client, customer):
        order = _make_order_via_service(customer)
        admin_client.delete(f"{ADMIN_ORDERS_URL}{order.id}/")
        resp = admin_client.get(f"{ADMIN_ORDERS_URL}{order.id}/")
        assert resp.status_code == 404

    def test_pedido_ya_eliminado_devuelve_404(self, admin_client, customer):
        # Una vez eliminado, get_order_by_id() ya no lo encuentra (is_deleted=False
        # es el filtro estándar) — el 400 de "ya está eliminado" en el service solo
        # se alcanza si algo más llama a delete_order() con un Order ya cargado.
        order = _make_order_via_service(customer)
        OrderService.delete_order(order)
        resp = admin_client.delete(f"{ADMIN_ORDERS_URL}{order.id}/")
        assert resp.status_code == 404

    def test_pedido_con_pago_confirmado_no_se_puede_eliminar(self, admin_client, customer):
        from decimal import Decimal

        from apps.payments.models import Payment, PaymentMethod, PaymentStatus, PaymentType

        order = _make_order_via_service(customer)
        Payment.objects.create(
            order=order,
            amount=Decimal("100.00"),
            payment_type=PaymentType.DEPOSIT,
            payment_method=PaymentMethod.BANK_TRANSFER,
            payment_status=PaymentStatus.CONFIRMED,
        )
        resp = admin_client.delete(f"{ADMIN_ORDERS_URL}{order.id}/")
        assert resp.status_code == 400
        order.refresh_from_db()
        assert order.is_deleted is False

    def test_cliente_no_puede_eliminar_pedido(self, auth_client, customer):
        order = _make_order_via_service(customer)
        resp = auth_client.delete(f"{ADMIN_ORDERS_URL}{order.id}/")
        assert resp.status_code == 403
        order.refresh_from_db()
        assert order.is_deleted is False

    def test_pedido_inexistente_devuelve_404(self, admin_client):
        import uuid

        resp = admin_client.delete(f"{ADMIN_ORDERS_URL}{uuid.uuid4()}/")
        assert resp.status_code == 404


@pytest.mark.django_db
class TestAdminBulkDeleteOrdersView:
    BULK_DELETE_URL = ADMIN_ORDERS_URL + "bulk-delete/"

    def test_elimina_varios_pedidos_a_la_vez(self, admin_client, customer):
        order1 = _make_order_via_service(customer)
        order2 = _make_order_via_service(customer)
        resp = admin_client.post(
            self.BULK_DELETE_URL,
            {"order_ids": [str(order1.id), str(order2.id)]},
            format="json",
        )
        assert resp.status_code == 200
        data = resp.data["data"]
        assert set(data["deleted"]) == {str(order1.id), str(order2.id)}
        assert data["failed"] == []

        order1.refresh_from_db()
        order2.refresh_from_db()
        assert order1.is_deleted is True
        assert order2.is_deleted is True

    def test_pedido_con_pago_confirmado_falla_los_demas_se_eliminan(self, admin_client, customer):
        from decimal import Decimal

        from apps.payments.models import Payment, PaymentMethod, PaymentStatus, PaymentType

        order_ok = _make_order_via_service(customer)
        order_pagado = _make_order_via_service(customer)
        Payment.objects.create(
            order=order_pagado,
            amount=Decimal("100.00"),
            payment_type=PaymentType.DEPOSIT,
            payment_method=PaymentMethod.BANK_TRANSFER,
            payment_status=PaymentStatus.CONFIRMED,
        )
        resp = admin_client.post(
            self.BULK_DELETE_URL,
            {"order_ids": [str(order_ok.id), str(order_pagado.id)]},
            format="json",
        )
        assert resp.status_code == 200
        data = resp.data["data"]
        assert data["deleted"] == [str(order_ok.id)]
        assert len(data["failed"]) == 1
        assert data["failed"][0]["id"] == str(order_pagado.id)
        assert "pagos confirmados" in data["failed"][0]["reason"]

        order_ok.refresh_from_db()
        order_pagado.refresh_from_db()
        assert order_ok.is_deleted is True
        assert order_pagado.is_deleted is False

    def test_id_inexistente_se_reporta_como_fallido(self, admin_client):
        import uuid

        missing_id = str(uuid.uuid4())
        resp = admin_client.post(self.BULK_DELETE_URL, {"order_ids": [missing_id]}, format="json")
        assert resp.status_code == 200
        data = resp.data["data"]
        assert data["deleted"] == []
        assert data["failed"][0]["id"] == missing_id

    def test_lista_vacia_devuelve_400(self, admin_client):
        resp = admin_client.post(self.BULK_DELETE_URL, {"order_ids": []}, format="json")
        assert resp.status_code == 400

    def test_id_invalido_devuelve_400(self, admin_client):
        resp = admin_client.post(self.BULK_DELETE_URL, {"order_ids": ["no-es-un-uuid"]}, format="json")
        assert resp.status_code == 400

    def test_cliente_no_puede_usar_bulk_delete(self, auth_client, customer):
        order = _make_order_via_service(customer)
        resp = auth_client.post(self.BULK_DELETE_URL, {"order_ids": [str(order.id)]}, format="json")
        assert resp.status_code == 403
        order.refresh_from_db()
        assert order.is_deleted is False


@pytest.mark.django_db
class TestAdminDashboard:
    def test_admin_gets_metrics(self, admin_client):
        resp = admin_client.get(DASHBOARD_URL)
        assert resp.status_code == 200
        data = resp.data["data"]
        assert "pending_orders" in data
        assert "quoted_orders" in data
        assert "printing_orders" in data
        assert "ready_orders" in data
        assert "pending_payments" in data
        assert "monthly_revenue" in data

    def test_customer_at_dashboard_returns_403(self, auth_client):
        resp = auth_client.get(DASHBOARD_URL)
        assert resp.status_code == 403

    def test_materials_agotados_aparecen_en_dashboard(self, admin_client):
        from apps.materials.models import Material, MaterialType

        agotado = Material.objects.create(
            name="PETG negro", material_type=MaterialType.PETG, price_per_kg="450.00", in_stock=False,
        )
        Material.objects.create(
            name="PLA blanco", material_type=MaterialType.PLA, price_per_kg="330.00", in_stock=True,
        )
        Material.objects.create(
            name="ABS agotado inactivo", material_type=MaterialType.ABS, price_per_kg="400.00",
            in_stock=False, is_active=False,
        )
        resp = admin_client.get(DASHBOARD_URL)
        assert resp.status_code == 200
        out_of_stock = resp.data["data"]["materials_out_of_stock"]
        names = [m["name"] for m in out_of_stock]
        assert names == ["PETG negro"]

    def test_monthly_revenue_excluye_pagos_eliminados(self, admin_client, customer):
        from decimal import Decimal

        from apps.payments.models import Payment, PaymentMethod, PaymentStatus, PaymentType

        order = _make_order_via_service(customer)
        Payment.objects.create(
            order=order,
            amount=Decimal("100.00"),
            payment_type=PaymentType.DEPOSIT,
            payment_method=PaymentMethod.BANK_TRANSFER,
            payment_status=PaymentStatus.CONFIRMED,
        )
        deleted_payment = Payment.objects.create(
            order=order,
            amount=Decimal("500.00"),
            payment_type=PaymentType.DEPOSIT,
            payment_method=PaymentMethod.BANK_TRANSFER,
            payment_status=PaymentStatus.CONFIRMED,
        )
        deleted_payment.is_deleted = True
        deleted_payment.save(update_fields=["is_deleted"])

        resp = admin_client.get(DASHBOARD_URL)

        assert resp.status_code == 200
        assert Decimal(resp.data["data"]["monthly_revenue"]) == Decimal("100.00")

    def test_monthly_revenue_excluye_pagos_de_pedidos_eliminados(self, admin_client, customer):
        """
        Eliminar un pedido (AdminOrderDetailView "Eliminar pedido") no borra
        sus pagos — sin filtrar también por order__is_deleted, un pago ya
        confirmado de un pedido de prueba eliminado seguía sumando a los
        ingresos del mes (encontrado en vivo: $19,413 de pedidos de prueba
        ya "eliminados" seguían contando como ingresos reales).
        """
        from decimal import Decimal

        from apps.payments.models import Payment, PaymentMethod, PaymentStatus, PaymentType

        order_real = _make_order_via_service(customer)
        Payment.objects.create(
            order=order_real,
            amount=Decimal("100.00"),
            payment_type=PaymentType.DEPOSIT,
            payment_method=PaymentMethod.BANK_TRANSFER,
            payment_status=PaymentStatus.CONFIRMED,
        )

        order_de_prueba = _make_order_via_service(customer)
        Payment.objects.create(
            order=order_de_prueba,
            amount=Decimal("19413.00"),
            payment_type=PaymentType.FULL_PAYMENT,
            payment_method=PaymentMethod.BANK_TRANSFER,
            payment_status=PaymentStatus.CONFIRMED,
        )
        order_de_prueba.is_deleted = True
        order_de_prueba.save(update_fields=["is_deleted"])

        resp = admin_client.get(DASHBOARD_URL)

        assert resp.status_code == 200
        assert Decimal(resp.data["data"]["monthly_revenue"]) == Decimal("100.00")


class TestDashboardRealProfit:
    def _delivered_with_quote(self, customer, admin_user, total, tax, subtotal, hours):
        from django.utils import timezone

        from apps.quotes.models import Quote, QuoteStatus

        order = _make_order_via_service(customer)
        Order.objects.filter(pk=order.pk).update(status="DELIVERED", delivered_at=timezone.now())
        zero = "0.00"
        Quote.objects.create(
            order=order, created_by=admin_user, weight_grams="10", print_time_hours=hours,
            material_cost=zero, energy_cost=zero, labor_cost=zero, post_processing_cost=zero,
            packaging_cost=zero, risk_cost=zero, subtotal=subtotal, profit_amount=zero,
            tax_amount=tax, total_price=total, quote_status=QuoteStatus.ACCEPTED,
        )
        return order

    def test_ganancia_real_descuenta_costo_e_iva(self, admin_client, customer, admin_user):
        # 116 cobrado − 16 IVA − 40 costo = 60 de ganancia en 2 h → $30/h
        self._delivered_with_quote(customer, admin_user, "116.00", "16.00", "40.00", "2.00")
        data = admin_client.get(DASHBOARD_URL).data["data"]
        assert data["monthly_profit"] == "60.00"
        assert data["monthly_profit_per_hour"] == "30.00"
        assert data["profit_by_month"][0]["orders"] == 1

    def test_pedido_eliminado_o_no_entregado_no_cuenta(self, admin_client, customer, admin_user):
        order = self._delivered_with_quote(customer, admin_user, "116.00", "16.00", "40.00", "2.00")
        Order.objects.filter(pk=order.pk).update(is_deleted=True)
        data = admin_client.get(DASHBOARD_URL).data["data"]
        assert data["monthly_profit"] == "0.00"
        assert data["monthly_profit_per_hour"] is None


@pytest.mark.django_db
class TestDashboardUnansweredQuotes:
    def _pending_quote(self, customer, admin_user, days_ago):
        from django.utils import timezone

        from apps.quotes.models import Quote

        order = _make_order_via_service(customer)
        zero = "0.00"
        quote = Quote.objects.create(
            order=order, created_by=admin_user, weight_grams="10", print_time_hours="1.00",
            material_cost=zero, energy_cost=zero, labor_cost=zero, post_processing_cost=zero,
            packaging_cost=zero, risk_cost=zero, subtotal="50.00", profit_amount=zero,
            tax_amount=zero, total_price="150.00",
        )
        Quote.objects.filter(pk=quote.pk).update(created_at=timezone.now() - timezone.timedelta(days=days_ago))
        return order

    def test_solo_pendientes_con_dos_dias_o_mas(self, admin_client, customer, admin_user):
        old = self._pending_quote(customer, admin_user, 3)
        self._pending_quote(customer, admin_user, 1)
        deleted = self._pending_quote(customer, admin_user, 5)
        Order.objects.filter(pk=deleted.pk).update(is_deleted=True)
        rows = admin_client.get(DASHBOARD_URL).data["data"]["unanswered_quotes"]
        assert [r["order_id"] for r in rows] == [str(old.pk)]
        assert rows[0]["total_price"] == "150.00"


@pytest.mark.django_db
class TestDashboardLateOrders:
    def test_solo_pedidos_sin_terminar_con_fecha_cercana_o_vencida(self, admin_client, customer, admin_user):
        from django.utils import timezone

        from apps.production.models import ProductionHistory

        today = timezone.localdate()

        def make(status, days):
            order = _make_order_via_service(customer)
            Order.objects.filter(pk=order.pk).update(status=status, estimated_delivery_date=today + timezone.timedelta(days=days))
            return order

        late = make(OrderStatus.PRINTING, -1)
        soon = make(OrderStatus.DEPOSIT_PAID, 2)
        make(OrderStatus.PRINTING, 5)  # lejos
        make(OrderStatus.READY, -3)  # ya está listo
        done_paid = make(OrderStatus.FULLY_PAID, -1)  # pagó al recoger, ya pasó por READY
        ProductionHistory.objects.create(order=done_paid, new_status=OrderStatus.READY, changed_by=admin_user)
        prepaid = make(OrderStatus.FULLY_PAID, 0)  # pagó completo antes de imprimir

        rows = admin_client.get(DASHBOARD_URL).data["data"]["late_orders"]
        assert [r["order_id"] for r in rows] == [str(late.pk), str(prepaid.pk), str(soon.pk)]
        assert rows[0]["days_left"] == -1


@pytest.mark.django_db
class TestDashboardBalancesDue:
    def test_saldo_es_total_aceptado_menos_pagos_confirmados(self, admin_client, customer, admin_user):
        from decimal import Decimal

        from apps.payments.models import Payment
        from apps.quotes.models import Quote, QuoteStatus

        def make(status, paid):
            order = _make_order_via_service(customer)
            Order.objects.filter(pk=order.pk).update(status=status)
            zero = "0.00"
            Quote.objects.create(
                order=order, created_by=admin_user, weight_grams="10", print_time_hours="1.00",
                material_cost=zero, energy_cost=zero, labor_cost=zero, post_processing_cost=zero,
                packaging_cost=zero, risk_cost=zero, subtotal="50.00", profit_amount=zero,
                tax_amount=zero, total_price="200.00", quote_status=QuoteStatus.ACCEPTED,
            )
            if paid:
                Payment.objects.create(order=order, amount=Decimal(paid), payment_type="DEPOSIT", payment_method="CASH", payment_status="CONFIRMED")
            return order

        owing = make(OrderStatus.READY, "100.00")
        make(OrderStatus.DELIVERED, "200.00")  # liquidado
        make(OrderStatus.PRINTING, "100.00")  # aún no está listo

        rows = admin_client.get(DASHBOARD_URL).data["data"]["balances_due"]
        assert [r["order_id"] for r in rows] == [str(owing.pk)]
        assert rows[0]["balance"] == "100.00"
