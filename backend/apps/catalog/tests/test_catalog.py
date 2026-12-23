"""Pruebas de la app catalog: precios, fechas comerciales y lectura de .gcode.3mf."""

from datetime import date
from decimal import Decimal

import pytest

from apps.catalog.models import Product, Season
from apps.catalog.services import (
    calculate_product_prices,
    get_upcoming_seasons,
    next_season_date,
)
from apps.configuration.models import BusinessConfig, Printer
from apps.materials.models import Material, MaterialType

PRODUCTS_URL = "/api/v1/admin/catalog/products/"
UPCOMING_URL = "/api/v1/admin/catalog/upcoming/"

def _make_config() -> BusinessConfig:
    return BusinessConfig.objects.create(
        material_cost_per_kg=Decimal("300.00"),
        electricity_rate_kwh=Decimal("4.7000"),
        labor_cost_per_hour=Decimal("60.00"),
        post_processing_cost_per_gram=Decimal("0"),
        packaging_cost=Decimal("0"),
        failure_percentage=Decimal("10.00"),
        profit_margin_percentage=Decimal("200.00"),  # margen Público
        urgent_multiplier=Decimal("1.30"),
        express_multiplier=Decimal("1.50"),
        full_payment_discount_percentage=Decimal("5.00"),
        deposit_deadline_hours=48,
        balance_deadline_days=7,
    )


def _make_bauble() -> Product:
    material = Material.objects.create(name="SUNLU PLA+", material_type=MaterialType.PLA, price_per_kg=Decimal("330.00"))
    printer = Printer.objects.create(
        name="A1", power_watts=110, purchase_cost=Decimal("9000.00"), estimated_lifetime_hours=3913
    )
    return Product.objects.create(
        name="Esferas",
        season=Season.CHRISTMAS,
        material=material,
        printer=printer,
        grams_per_piece=Decimal("40.30"),
        print_hours_per_piece=Decimal("2.890"),
        pieces_per_plate=4,
        labor_minutes_per_piece=Decimal("5"),
        extra_cost_per_piece=Decimal("1.00"),
    )


@pytest.mark.django_db
class TestPrices:
    def test_costo_y_tres_precios_de_la_esfera(self):
        result = calculate_product_prices(_make_bauble(), _make_config())
        b = result["breakdown"]
        assert b["material"] == Decimal("13.30")  # 40.3 g × $330/kg
        assert b["energy"] == Decimal("1.49")  # 2.89 h × 0.11 kW × $4.70
        assert b["depreciation"] == Decimal("6.65")  # 2.89 h × $9,000 / 3,913 h
        assert b["waste"] == Decimal("2.14")  # 10% de lo anterior
        assert b["labor"] == Decimal("5.00")
        assert result["cost"] == Decimal("29.58")
        # Tipos sembrados por la migración: Público 200, Amigos 100, Familiares 100, Mayoreo 75
        prices = {t["name"]: t["price"] for t in result["tiers"]}
        assert prices == {"Público": Decimal("89"), "Amigos": Decimal("60"), "Familiares": Decimal("60"), "Mayoreo": Decimal("52")}

    def test_paquetes_con_descuento_y_ahorro(self):
        product = _make_bauble()
        product.bundles = [
            {"pieces": 8, "discount_percentage": "15"},
            {"pieces": 4, "discount_percentage": "50"},
        ]
        bundles = calculate_product_prices(product, _make_config())["bundles"]
        caja = bundles[0]
        # 29.58 × 3 × 8 × 0.85 = 603.43 → $604
        assert caja["total"] == Decimal("604")
        assert caja["per_piece"] == Decimal("75.50")
        assert caja["savings"] == Decimal("108")  # 8 × $89 − $604
        assert caja["below_lowest_price"] is False
        # 50% deja la pieza en $44.50, abajo del mayoreo ($52)
        assert bundles[1]["below_lowest_price"] is True

    def test_sin_config_ni_impresora_solo_cuenta_material_y_extras(self):
        product = _make_bauble()
        product.printer = None
        result = calculate_product_prices(product, None)
        assert result["cost"] == Decimal("14.30")
        assert result["breakdown"]["energy"] == Decimal("0.00")


class TestSeasons:
    def test_dia_del_padre_es_tercer_domingo_de_junio(self):
        assert next_season_date(Season.FATHERS_DAY, date(2027, 1, 1)) == date(2027, 6, 20)

    def test_fecha_ya_pasada_salta_al_siguiente_anio(self):
        assert next_season_date(Season.VALENTINES, date(2026, 11, 16)) == date(2027, 2, 14)
        assert next_season_date(Season.CHRISTMAS, date(2026, 12, 25)) == date(2026, 12, 25)

    @pytest.mark.django_db
    def test_proximas_fechas_ordenadas_y_aviso_de_produccion(self):
        _make_bauble()
        rows = get_upcoming_seasons(date(2026, 11, 16))
        assert rows[0]["season"] == Season.CHRISTMAS
        assert rows[0]["days_left"] == 39
        assert rows[0]["should_be_producing"] is True
        assert rows[0]["product_count"] == 1
        assert all(r["season"] != Season.ALL_YEAR for r in rows)




@pytest.mark.django_db
class TestViews:
    def test_admin_crea_y_lista_con_precios(self, admin_client):
        _make_config()
        resp = admin_client.post(
            PRODUCTS_URL,
            {"name": "Esfera", "season": "CHRISTMAS", "grams_per_piece": "40.3", "print_hours_per_piece": "2.89"},
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["data"]["pricing"]["tiers"][0]["name"] == "Público"
        resp = admin_client.get(PRODUCTS_URL, {"season": "CHRISTMAS"})
        assert resp.data["data"]["count"] == 1

    def test_valida_gramos_positivos_y_temporada(self, admin_client):
        resp = admin_client.post(
            PRODUCTS_URL, {"name": "X", "grams_per_piece": "0", "print_hours_per_piece": "1"}, format="json"
        )
        assert resp.status_code == 400
        assert admin_client.get(PRODUCTS_URL, {"season": "NOPE"}).status_code == 400

    def test_guarda_paquetes_ordenados(self, admin_client):
        resp = admin_client.post(
            PRODUCTS_URL,
            {
                "name": "Esfera",
                "grams_per_piece": "40",
                "print_hours_per_piece": "2",
                "bundles": [{"pieces": 8, "discount_percentage": "15"}, {"pieces": 4, "discount_percentage": "10"}],
            },
            format="json",
        )
        assert resp.status_code == 201
        assert [b["pieces"] for b in resp.data["data"]["bundles"]] == [4, 8]
        assert len(resp.data["data"]["pricing"]["bundles"]) == 2
        assert Product.objects.get().bundles[0] == {"pieces": 4, "discount_percentage": "10.0"}

    def test_rechaza_paquetes_invalidos(self, admin_client):
        base = {"name": "X", "grams_per_piece": "1", "print_hours_per_piece": "1"}
        repetidos = [{"pieces": 4, "discount_percentage": "10"}, {"pieces": 4, "discount_percentage": "5"}]
        una_pieza = [{"pieces": 1, "discount_percentage": "10"}]
        for bundles in (repetidos, una_pieza):
            resp = admin_client.post(PRODUCTS_URL, {**base, "bundles": bundles}, format="json")
            assert resp.status_code == 400

    def test_cliente_no_tiene_acceso(self, auth_client):
        assert auth_client.get(PRODUCTS_URL).status_code == 403
        assert auth_client.get(UPCOMING_URL).status_code == 403

    def test_editar_y_eliminar(self, admin_client):
        product = _make_bauble()
        url = f"{PRODUCTS_URL}{product.id}/"
        assert admin_client.put(url, {"name": "Esferas rojas"}, format="json").data["data"]["name"] == "Esferas rojas"
        assert admin_client.delete(url).status_code == 200
        assert admin_client.get(url).status_code == 404

    def test_existencia_se_actualiza_y_no_acepta_negativos(self, admin_client):
        product = _make_bauble()
        url = f"{PRODUCTS_URL}{product.id}/"
        assert admin_client.put(url, {"stock_quantity": 5}, format="json").data["data"]["stock_quantity"] == 5
        assert admin_client.put(url, {"stock_quantity": -1}, format="json").status_code == 400




@pytest.mark.django_db
def test_vista_previa_calcula_sin_guardar(admin_client):
    _make_config()
    resp = admin_client.post(
        "/api/v1/admin/catalog/products/preview/",
        {"name": "Kit", "grams_per_piece": "100", "print_hours_per_piece": "2"},
        format="json",
    )
    assert resp.status_code == 200
    tiers = resp.data["data"]["tiers"]
    assert [t["name"] for t in tiers] == ["Público", "Amigos", "Familiares", "Mayoreo"]
    assert str(tiers[0]["margin"]) == "200.00"
    assert Product.objects.count() == 0


@pytest.mark.django_db
class TestStockSales:
    def _product(self, stock=3):
        product = _make_bauble()
        product.stock_quantity = stock
        product.save()
        return product

    def test_vender_resta_existencia_y_congela_costo(self, admin_client):
        product = self._product()
        resp = admin_client.post(f"{PRODUCTS_URL}{product.id}/sell/", {"quantity": 2, "unit_price": "50.00", "tier_name": "Público"}, format="json")
        assert resp.status_code == 201
        product.refresh_from_db()
        assert product.stock_quantity == 1
        assert Decimal(resp.data["data"]["unit_cost"]) > 0

    def test_no_vende_mas_de_lo_que_hay(self, admin_client):
        product = self._product(stock=1)
        resp = admin_client.post(f"{PRODUCTS_URL}{product.id}/sell/", {"quantity": 2, "unit_price": "50.00"}, format="json")
        assert resp.status_code == 400
        assert "Solo hay 1" in resp.data["message"]

    def test_deshacer_regresa_las_piezas(self, admin_client):
        product = self._product()
        sale_id = admin_client.post(f"{PRODUCTS_URL}{product.id}/sell/", {"quantity": 2, "unit_price": "50.00"}, format="json").data["data"]["id"]
        assert admin_client.get("/api/v1/admin/catalog/sales/").data["data"][0]["id"] == sale_id
        assert admin_client.delete(f"/api/v1/admin/catalog/sales/{sale_id}/").status_code == 200
        product.refresh_from_db()
        assert product.stock_quantity == 3

    def test_venta_suma_al_dashboard(self, admin_client):
        product = self._product()
        sale = admin_client.post(f"{PRODUCTS_URL}{product.id}/sell/", {"quantity": 2, "unit_price": "50.00"}, format="json").data["data"]
        data = admin_client.get("/api/v1/admin/dashboard/").data["data"]
        expected = (Decimal("50.00") - Decimal(sale["unit_cost"])) * 2
        assert Decimal(data["monthly_profit"]) == expected
        assert Decimal(data["monthly_revenue"]) == Decimal("100.00")
        assert data["profit_by_month"][-1]["stock_sales"] == 1

    def test_cliente_no_puede_vender(self, auth_client):
        product = self._product()
        assert auth_client.post(f"{PRODUCTS_URL}{product.id}/sell/", {"quantity": 1, "unit_price": "5"}, format="json").status_code == 403


@pytest.mark.django_db
class TestMarketCeilings:
    URL = "/api/v1/admin/catalog/ceilings/"

    def test_crear_listar_y_origen_por_fecha(self, admin_client):
        from django.utils import timezone

        today = timezone.localdate()
        admin_client.post(self.URL, {"name": "Llavero", "price_per_piece": "45", "observed_on": str(today)}, format="json")
        old = admin_client.post(self.URL, {"name": "Figura", "price_per_piece": "120", "observed_on": "2025-01-01"}, format="json")
        assert old.status_code == 201
        origins = {c["name"]: c["origin"] for c in admin_client.get(self.URL).data["data"]}
        assert origins["Llavero"] == "A"
        assert origins["Figura"] == "B"

    def test_valida_precio_y_borra(self, admin_client):
        assert admin_client.post(self.URL, {"name": "X", "price_per_piece": "0", "observed_on": "2026-12-01"}, format="json").status_code == 400
        cid = admin_client.post(self.URL, {"name": "X", "price_per_piece": "5", "observed_on": "2026-12-01"}, format="json").data["data"]["id"]
        assert admin_client.put(f"{self.URL}{cid}/", {"licensed": True}, format="json").data["data"]["licensed"] is True
        assert admin_client.delete(f"{self.URL}{cid}/").status_code == 200
        assert admin_client.delete(f"{self.URL}{cid}/").status_code == 404

    def test_cliente_sin_acceso(self, auth_client):
        assert auth_client.get(self.URL).status_code == 403


@pytest.mark.django_db
class TestExpenses:
    URL = "/api/v1/admin/catalog/expenses/"

    def test_registra_resume_y_borra(self, admin_client, customer, admin_user):
        from django.utils import timezone

        from apps.orders.models import Order, OrderStatus, RequestType
        from apps.quotes.models import Quote, QuoteStatus

        today = timezone.localdate().isoformat()
        r = admin_client.post(self.URL, {"spent_on": today, "concept": "PLA negro 1 kg", "category": "FILAMENT", "amount": "330"}, format="json")
        assert r.status_code == 201
        admin_client.post(self.URL, {"spent_on": today, "concept": "Boquilla", "category": "PARTS", "amount": "120"}, format="json")
        assert admin_client.post(self.URL, {"spent_on": today, "concept": "x", "category": "FILAMENT", "amount": "0"}, format="json").status_code == 400

        order = Order.objects.create(
            customer=customer, request_type=RequestType.REFERENCE, title="P", description="T",
            quantity=1, priority="NORMAL", status=OrderStatus.DELIVERED, delivered_at=timezone.now(),
        )
        zero = "0.00"
        Quote.objects.create(
            order=order, created_by=admin_user, weight_grams="10", print_time_hours="1.00",
            material_cost="80.00", energy_cost=zero, labor_cost=zero, post_processing_cost=zero,
            packaging_cost=zero, risk_cost=zero, subtotal="80.00", profit_amount=zero,
            tax_amount=zero, total_price="200.00", quote_status=QuoteStatus.ACCEPTED,
        )

        data = admin_client.get(self.URL).data["data"]
        assert len(data["expenses"]) == 2
        assert data["summary"]["filament_spent"] == "330.00"
        assert data["summary"]["material_charged"] == "80.00"
        assert data["summary"]["by_month"][-1]["total"] == "450.00"

        expense_id = r.data["data"]["id"]
        assert admin_client.delete(f"{self.URL}{expense_id}/").status_code == 200
        assert admin_client.delete(f"{self.URL}{expense_id}/").status_code == 404
