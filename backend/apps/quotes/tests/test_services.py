"""
Tests de servicios de la app quotes.
Casos del plan: 19-27, 30, 31, 54.

QuoteCalculatorService: cobertura 100% requerida.
QuoteService: create, accept, reject, expire.
"""

from decimal import Decimal

import pytest

from apps.authentication.models import User
from apps.configuration.models import BusinessConfig, LaborTaskType, Printer
from apps.loyalty.models import DiscountCode, DiscountRedemption, DiscountType
from apps.orders.models import EventType, Order, OrderEvent, OrderStatus, RequestType
from apps.payments.models import Payment, PaymentType
from apps.quotes.models import Quote, QuoteLaborEntry, QuoteSnapshot, QuoteStatus
from apps.quotes.services import ProfitabilityReportService, QuoteCalculatorService, QuoteService

# 750 minutos × $15.00/h = $187.50 — reproduce el mismo labor_cost que el
# ejemplo oficial usaba con print_time_hours × labor_cost_per_hour (12.5h × 15.00).
LABOR_ENTRIES_187_50 = [{"hourly_rate": Decimal("15.00"), "minutes": Decimal("750.00")}]

# --- Helpers de fixtures ---


def _make_config(**kwargs) -> BusinessConfig:
    """
    Crea BusinessConfig con valores del documento 05-cost-calculator.md.
    electricity_rate_kwh=2.0 MXN/kWh (tarifa CFE inicial).
    """
    defaults = dict(
        material_cost_per_kg=Decimal("25.00"),
        electricity_rate_kwh=Decimal("2.0000"),
        labor_cost_per_hour=Decimal("15.00"),
        post_processing_cost_per_gram=Decimal("0.05"),
        packaging_cost=Decimal("2.00"),
        failure_percentage=Decimal("10.00"),
        profit_margin_percentage=Decimal("30.00"),
        urgent_multiplier=Decimal("1.30"),
        express_multiplier=Decimal("1.50"),
        full_payment_discount_percentage=Decimal("5.00"),
        deposit_deadline_hours=48,
        balance_deadline_days=7,
    )
    defaults.update(kwargs)
    return BusinessConfig.objects.create(**defaults)


def _make_printer(power_watts: int = 250, **kwargs) -> Printer:
    """
    Crea una impresora en el catálogo.
    250W reproduce el ejemplo oficial: (250/1000) × 12.5h × 2.0 MXN/kWh = 6.25 MXN.
    """
    kwargs.setdefault("name", "Prueba")
    kwargs.setdefault("brand", "Test")
    return Printer.objects.create(
        power_watts=power_watts,
        **kwargs,
    )


def _make_order(customer, status=OrderStatus.RECEIVED, priority="NORMAL") -> Order:
    return Order.objects.create(
        customer=customer,
        request_type=RequestType.REFERENCE,
        title="Casco Mandaloriano",
        description="Escala 1:1",
        quantity=1,
        priority=priority,
        status=status,
    )


def _make_quote_direct(order, admin_user, status=QuoteStatus.PENDING) -> Quote:
    """Crea un Quote directamente sin usar el servicio (para aislar pruebas)."""
    return Quote.objects.create(
        order=order,
        created_by=admin_user,
        weight_grams=Decimal("250.00"),
        print_time_hours=Decimal("12.50"),
        material_cost=Decimal("6.25"),
        energy_cost=Decimal("6.25"),
        labor_cost=Decimal("187.50"),
        post_processing_cost=Decimal("12.50"),
        packaging_cost=Decimal("2.00"),
        risk_cost=Decimal("1.25"),
        shipping_cost=Decimal("120.00"),
        subtotal=Decimal("335.75"),
        profit_amount=Decimal("100.73"),
        discount_amount=Decimal("0.00"),
        total_price=Decimal("436.48"),
        quote_status=status,
    )


# --- QuoteCalculatorService ---


@pytest.mark.django_db
class TestQuoteCalculatorService:
    """Cobertura 100% requerida por el plan de pruebas."""

    def test_calculo_normal_coincide_con_ejemplo_oficial(self, db):
        """
        Caso 24: ejemplo del documento 05-cost-calculator.md.
        weight=250g, time=12.5h, NORMAL, shipping=120, full_payment=False.
        Impresora 250W + tarifa 2.0 MXN/kWh → energy = (250/1000)×12.5×2.0 = 6.25 MXN.
        """
        config = _make_config()
        printer = _make_printer(power_watts=250)
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            priority="NORMAL",
            shipping_cost=Decimal("120.00"),
            full_payment_selected=False,
            printer=printer,
            config=config,
            labor_entries=LABOR_ENTRIES_187_50,
        )
        assert result["material_cost"] == Decimal("6.25")
        assert result["energy_cost"] == Decimal("6.25")
        assert result["labor_cost"] == Decimal("187.50")
        assert result["post_processing_cost"] == Decimal("12.50")
        assert result["packaging_cost"] == Decimal("2.00")
        assert result["risk_cost"] == Decimal("1.25")
        assert result["subtotal"] == Decimal("335.75")
        assert result["profit_amount"] == Decimal("100.73")
        assert result["discount_amount"] == Decimal("0.00")
        assert result["tax_amount"] == Decimal("69.84")
        assert result["rounding_adjustment"] == Decimal("0.69")
        assert result["total_price"] == Decimal("507.00")

    def test_calculo_urgente_aplica_multiplicador(self, db):
        """Caso 25: prioridad URGENT aplica urgent_multiplier = 1.30."""
        config = _make_config()
        printer = _make_printer()
        normal = QuoteCalculatorService.calculate(
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            printer=printer,
            config=config,
        )
        urgent = QuoteCalculatorService.calculate(
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            priority="URGENT",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            printer=printer,
            config=config,
        )
        assert urgent["priority_multiplier"] == Decimal("1.30")
        assert urgent["total_price"] > normal["total_price"]

    def test_calculo_express_aplica_multiplicador(self, db):
        """Caso 26: prioridad EXPRESS aplica express_multiplier = 1.50."""
        config = _make_config()
        printer = _make_printer()
        normal = QuoteCalculatorService.calculate(
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            printer=printer,
            config=config,
        )
        express = QuoteCalculatorService.calculate(
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            priority="EXPRESS",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            printer=printer,
            config=config,
        )
        assert express["priority_multiplier"] == Decimal("1.50")
        assert express["total_price"] > normal["total_price"]

    def test_descuento_pago_completo_es_cinco_porciento(self, db):
        """Caso 27: descuento de pago completo = 5% sobre total antes de descuento."""
        config = _make_config()
        printer = _make_printer(power_watts=250)
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            priority="NORMAL",
            shipping_cost=Decimal("120.00"),
            full_payment_selected=True,
            printer=printer,
            config=config,
            labor_entries=LABOR_ENTRIES_187_50,
        )
        # El documento muestra 414.66, pero usa total_before_discount redondeado (436.48).
        # El código opera con el valor exacto (436.475), por eso el total real es 414.65.
        # Aquí el total exacto ya cae en un peso entero (481.00), así que el
        # redondeo no agrega nada.
        assert result["discount_amount"] == Decimal("21.82")
        assert result["tax_amount"] == Decimal("66.34")
        assert result["rounding_adjustment"] == Decimal("0.00")
        assert result["total_price"] == Decimal("481.00")

    def test_sin_pago_completo_no_hay_descuento(self, db):
        config = _make_config()
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("5.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            config=config,
        )
        assert result["discount_amount"] == Decimal("0.00")

    def test_sin_envio_shipping_cost_es_cero(self, db):
        config = _make_config()
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("5.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            config=config,
        )
        assert result["shipping_cost"] == Decimal("0.00")

    def test_con_envio_incluye_en_subtotal(self, db):
        config = _make_config()
        sin_envio = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("5.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            config=config,
        )
        con_envio = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("5.00"),
            priority="NORMAL",
            shipping_cost=Decimal("100.00"),
            full_payment_selected=False,
            config=config,
        )
        assert con_envio["subtotal"] > sin_envio["subtotal"]
        assert con_envio["total_price"] > sin_envio["total_price"]

    def test_sin_impresora_energy_cost_es_cero(self, db):
        """Sin impresora no se puede calcular energía → energy_cost = 0.00."""
        config = _make_config()
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("200.00"),
            print_time_hours=Decimal("8.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            config=config,
        )
        assert result["energy_cost"] == Decimal("0.00")

    def test_impresora_mas_potente_genera_mayor_energy_cost(self, db):
        """Impresora de 400W consume más que una de 150W al mismo tiempo."""
        config = _make_config()
        low = _make_printer(power_watts=150, name="Low", brand="A")
        high = _make_printer(power_watts=400, name="High", brand="B")
        r_low = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("5.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            printer=low,
            config=config,
        )
        r_high = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("5.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            printer=high,
            config=config,
        )
        assert r_high["energy_cost"] > r_low["energy_cost"]

    def test_sin_impresora_depreciation_cost_es_cero(self, db):
        config = _make_config()
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("200.00"),
            print_time_hours=Decimal("8.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            config=config,
        )
        assert result["depreciation_cost"] == Decimal("0.00")

    def test_impresora_sin_datos_de_depreciacion_no_bloquea_y_da_cero(self, db):
        """Impresora sin purchase_cost/estimated_lifetime_hours capturados: $0, no truena."""
        config = _make_config()
        printer = _make_printer(power_watts=200)
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("200.00"),
            print_time_hours=Decimal("8.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            printer=printer,
            config=config,
        )
        assert result["depreciation_cost"] == Decimal("0.00")

    def test_impresora_con_datos_de_depreciacion_calcula_costo_prorrateado(self, db):
        """$12,000 de compra / 5,000h de vida útil × 10h de impresión = $24.00."""
        config = _make_config()
        printer = _make_printer(
            power_watts=200,
            purchase_cost=Decimal("12000.00"),
            estimated_lifetime_hours=5000,
        )
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("200.00"),
            print_time_hours=Decimal("10.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            printer=printer,
            config=config,
        )
        assert result["depreciation_cost"] == Decimal("24.00")
        assert result["base_cost"] >= Decimal("24.00")

    def test_prioridad_invalida_lanza_value_error(self, db):
        config = _make_config()
        with pytest.raises(ValueError, match="Prioridad inválida"):
            QuoteCalculatorService.calculate(
                weight_grams=Decimal("100.00"),
                print_time_hours=Decimal("5.00"),
                priority="SUPER",
                shipping_cost=Decimal("0.00"),
                full_payment_selected=False,
                config=config,
            )

    def test_sin_config_activa_lanza_value_error(self, db):
        # No hay BusinessConfig en la DB → debe lanzar error
        with pytest.raises(ValueError, match="No existe configuración"):
            QuoteCalculatorService.calculate(
                weight_grams=Decimal("100.00"),
                print_time_hours=Decimal("5.00"),
                priority="NORMAL",
                shipping_cost=Decimal("0.00"),
                full_payment_selected=False,
            )

    def test_todos_los_montos_son_decimal(self, db):
        """Caso 31: verificar que no se usan floats en resultados."""
        config = _make_config()
        printer = _make_printer()
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("5.00"),
            priority="NORMAL",
            shipping_cost=Decimal("50.00"),
            full_payment_selected=False,
            printer=printer,
            config=config,
        )
        campos_monetarios = [
            "material_cost",
            "energy_cost",
            "labor_cost",
            "post_processing_cost",
            "packaging_cost",
            "risk_cost",
            "shipping_cost",
            "subtotal",
            "profit_amount",
            "discount_amount",
            "total_price",
        ]
        for campo in campos_monetarios:
            assert isinstance(result[campo], Decimal), f"{campo} no es Decimal"

    def test_redondeo_a_dos_decimales(self, db):
        """Caso 30: todos los montos tienen exactamente 2 decimales."""
        config = _make_config()
        printer = _make_printer()
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("333.33"),
            print_time_hours=Decimal("7.77"),
            priority="URGENT",
            shipping_cost=Decimal("85.00"),
            full_payment_selected=True,
            printer=printer,
            config=config,
        )
        campos_monetarios = [
            "material_cost",
            "energy_cost",
            "labor_cost",
            "post_processing_cost",
            "packaging_cost",
            "risk_cost",
            "subtotal",
            "profit_amount",
            "discount_amount",
            "total_price",
        ]
        for campo in campos_monetarios:
            valor = result[campo]
            # Verifica que el valor ya está redondeado a 2 decimales
            assert valor == valor.quantize(Decimal("0.01")), f"{campo}={valor} no está redondeado a 2 decimales"

    def test_config_recibida_externamente(self, db):
        """Cuando se pasa config, no debe ir a la DB a buscarla."""
        config = _make_config()
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("5.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            config=config,
        )
        assert result["config"] == config

    def test_labor_cost_es_cero_sin_entries(self, db):
        """Sin labor_entries, la mano de obra es 0 — ya no depende de print_time_hours."""
        config = _make_config()
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("40.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            config=config,
        )
        assert result["labor_cost"] == Decimal("0.00")
        assert result["labor_entries_detail"] == []

    def test_labor_cost_ignora_print_time_hours(self, db):
        """print_time_hours solo debe afectar energy_cost, nunca labor_cost."""
        config = _make_config()
        printer = _make_printer(power_watts=250)
        corto = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("1.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            printer=printer,
            config=config,
            labor_entries=LABOR_ENTRIES_187_50,
        )
        largo = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("100.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            printer=printer,
            config=config,
            labor_entries=LABOR_ENTRIES_187_50,
        )
        assert corto["labor_cost"] == largo["labor_cost"] == Decimal("187.50")
        assert corto["energy_cost"] < largo["energy_cost"]

    def test_labor_cost_suma_varias_entries(self, db):
        """Mano de obra propia + trabajador extra se suman en labor_cost."""
        config = _make_config()
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("5.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            config=config,
            labor_entries=[
                {"hourly_rate": Decimal("40.00"), "minutes": Decimal("17.00")},  # $11.33 (mi tiempo)
                {"worker_name": "Ana", "hourly_rate": Decimal("60.00"), "minutes": Decimal("30.00")},  # $30.00
            ],
        )
        assert result["labor_cost"] == Decimal("41.33")
        assert len(result["labor_entries_detail"]) == 2
        assert result["labor_entries_detail"][1]["worker_name"] == "Ana"
        assert result["labor_entries_detail"][1]["cost"] == Decimal("30.00")

    def test_profit_margin_override_reemplaza_el_de_config(self, db):
        """Si se pasa profit_margin_percentage, se usa en vez del de BusinessConfig."""
        config = _make_config(profit_margin_percentage=Decimal("30.00"))
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("5.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            config=config,
            profit_margin_percentage=Decimal("0.00"),
        )
        assert result["profit_amount"] == Decimal("0.00")
        assert result["profit_margin_percentage_used"] == Decimal("0.00")

    def test_profit_margin_override_acepta_500_por_ciento(self, db):
        """El margen debe poder ir de 0% a 500% (o más) sin restricción."""
        config = _make_config(profit_margin_percentage=Decimal("30.00"))
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("5.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            config=config,
            profit_margin_percentage=Decimal("500.00"),
        )
        # subtotal = material(2.50) + risk(0.25) = 2.75 (sin impresora, sin post-procesado)
        assert result["profit_amount"] == result["subtotal"] * 5

    def test_sin_override_usa_el_margen_de_config(self, db):
        """Sin pasar profit_margin_percentage, se comporta igual que antes (usa config)."""
        config = _make_config(profit_margin_percentage=Decimal("30.00"))
        result = QuoteCalculatorService.calculate(
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("5.00"),
            priority="NORMAL",
            shipping_cost=Decimal("0.00"),
            full_payment_selected=False,
            config=config,
        )
        # subtotal (sin redondear) = material(2.50) + post_procesado(5.00) + empaque(2.00) + riesgo(0.25) = 9.75
        # profit_amount = 9.75 × 0.30 = 2.925 → redondeado (ROUND_HALF_UP) = 2.93
        assert result["profit_margin_percentage_used"] == Decimal("30.00")
        assert result["profit_amount"] == Decimal("2.93")


# --- QuoteService ---


@pytest.mark.django_db
class TestCreateQuote:
    def test_crea_cotizacion_para_el_pedido(self, customer, admin_user):
        """Caso 19: admin genera cotización."""
        _make_config()
        order = _make_order(customer)
        quote = QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            shipping_cost=Decimal("120.00"),
            created_by=admin_user,
        )
        assert quote.id is not None
        assert quote.quote_status == QuoteStatus.PENDING
        assert quote.order == order
        assert quote.created_by == admin_user

    def test_crea_snapshot(self, customer, admin_user):
        """Caso 20: snapshot de configuración creado."""
        _make_config()
        order = _make_order(customer)
        quote = QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            shipping_cost=Decimal("0.00"),
            created_by=admin_user,
        )
        assert QuoteSnapshot.objects.filter(quote=quote).exists()

    def test_impresora_con_depreciacion_se_guarda_en_quote_y_snapshot(self, customer, admin_user):
        _make_config()
        order = _make_order(customer)
        printer = _make_printer(
            power_watts=200,
            purchase_cost=Decimal("10000.00"),
            estimated_lifetime_hours=2000,
        )
        # 10000/2000 × 5h = 25.00
        quote = QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("100.00"),
            print_time_hours=Decimal("5.00"),
            shipping_cost=Decimal("0.00"),
            created_by=admin_user,
            printer_id=str(printer.id),
        )
        assert quote.depreciation_cost == Decimal("25.00")
        assert quote.snapshot.printer_purchase_cost == Decimal("10000.00")
        assert quote.snapshot.printer_estimated_lifetime_hours == 2000

    def test_crea_evento_quote_created(self, customer, admin_user):
        """Casos 21, 54: evento QUOTE_CREATED generado."""
        _make_config()
        order = _make_order(customer)
        quote = QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            shipping_cost=Decimal("0.00"),
            created_by=admin_user,
        )
        evento = OrderEvent.objects.filter(
            order=order,
            event_type=EventType.QUOTE_CREATED,
        ).first()
        assert evento is not None
        assert str(quote.id) in evento.metadata["quote_id"]

    def test_invalida_cotizaciones_pending_previas(self, customer, admin_user):
        """Solo puede existir una PENDING activa por pedido."""
        _make_config()
        order = _make_order(customer)
        QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("200.00"),
            print_time_hours=Decimal("10.00"),
            shipping_cost=Decimal("0.00"),
            created_by=admin_user,
        )
        # La primera cotización queda QUOTED después de la transición;
        # la segunda debe invalidar cualquier PENDING del mismo pedido
        # Ponemos la primera de vuelta a PENDING manualmente para simular el caso
        Quote.objects.filter(order=order).update(quote_status=QuoteStatus.PENDING)
        order.status = OrderStatus.RECEIVED
        order.save()
        QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            shipping_cost=Decimal("0.00"),
            created_by=admin_user,
        )
        pendientes = Quote.objects.filter(
            order=order,
            quote_status=QuoteStatus.PENDING,
        ).count()
        assert pendientes == 1

    def test_transiciona_pedido_a_quoted(self, customer, admin_user):
        _make_config()
        order = _make_order(customer)
        QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            shipping_cost=Decimal("0.00"),
            created_by=admin_user,
        )
        order.refresh_from_db()
        assert order.status == OrderStatus.QUOTED

    def test_crea_quote_labor_entries(self, customer, admin_user):
        """Las líneas de mano de obra quedan guardadas con su costo congelado."""
        _make_config()
        task_type = LaborTaskType.objects.create(name="Post-procesado")
        order = _make_order(customer)
        quote = QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            shipping_cost=Decimal("0.00"),
            created_by=admin_user,
            labor_entries=[
                {"task_type_id": task_type.id, "hourly_rate": Decimal("40.00"), "minutes": Decimal("30.00")},
                {"worker_name": "Ana", "hourly_rate": Decimal("60.00"), "minutes": Decimal("15.00")},
            ],
        )
        entries = list(QuoteLaborEntry.objects.filter(quote=quote).order_by("created_at"))
        assert len(entries) == 2
        assert entries[0].task_type_id == task_type.id
        assert entries[0].cost == Decimal("20.00")
        assert entries[1].worker_name == "Ana"
        assert entries[1].cost == Decimal("15.00")
        assert quote.labor_cost == Decimal("35.00")

    def test_task_type_id_inexistente_lanza_error(self, customer, admin_user):
        """Un task_type_id borrado/inválido debe fallar limpio, no como IntegrityError."""
        import uuid

        _make_config()
        order = _make_order(customer)
        with pytest.raises(ValueError, match="no encontrada"):
            QuoteService.create_quote(
                order=order,
                weight_grams=Decimal("250.00"),
                print_time_hours=Decimal("12.50"),
                shipping_cost=Decimal("0.00"),
                created_by=admin_user,
                labor_entries=[
                    {"task_type_id": uuid.uuid4(), "hourly_rate": Decimal("40.00"), "minutes": Decimal("30.00")},
                ],
            )
        assert not Quote.objects.filter(order=order).exists()

    def test_sin_labor_entries_no_crea_filas(self, customer, admin_user):
        _make_config()
        order = _make_order(customer)
        quote = QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            shipping_cost=Decimal("0.00"),
            created_by=admin_user,
        )
        assert quote.labor_cost == Decimal("0.00")
        assert not QuoteLaborEntry.objects.filter(quote=quote).exists()

    def test_profit_margin_override_se_guarda_en_snapshot(self, customer, admin_user):
        """El margen usado (override) queda en el snapshot, no el default de config."""
        _make_config(profit_margin_percentage=Decimal("30.00"))
        order = _make_order(customer)
        quote = QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            shipping_cost=Decimal("0.00"),
            created_by=admin_user,
            profit_margin_percentage=Decimal("75.00"),
        )
        # subtotal (sin redondear) = material(6.25) + post_procesado(12.50) + empaque(2.00) + riesgo(0.625) = 21.375
        # profit_amount = 21.375 × 0.75 = 16.03125 → redondeado (ROUND_HALF_UP) = 16.03
        assert quote.snapshot.profit_margin_percentage == Decimal("75.00")
        assert quote.profit_amount == Decimal("16.03")

    def test_sin_override_snapshot_guarda_el_margen_de_config(self, customer, admin_user):
        _make_config(profit_margin_percentage=Decimal("30.00"))
        order = _make_order(customer)
        quote = QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            shipping_cost=Decimal("0.00"),
            created_by=admin_user,
        )
        assert quote.snapshot.profit_margin_percentage == Decimal("30.00")


@pytest.mark.django_db
class TestAcceptQuote:
    def _setup(self, customer, admin_user):
        """Crea un pedido en QUOTED con una cotización PENDING."""
        _make_config()
        order = _make_order(customer)
        QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            shipping_cost=Decimal("120.00"),
            created_by=admin_user,
        )
        order.refresh_from_db()
        quote = Quote.objects.get(order=order, quote_status=QuoteStatus.PENDING)
        return order, quote

    def test_acepta_cotizacion_pending_con_deposito(self, customer, admin_user):
        """Caso 22: cliente acepta con DEPOSIT."""
        order, quote = self._setup(customer, admin_user)
        QuoteService.accept_quote(quote=quote, payment_option="DEPOSIT", user=customer)
        quote.refresh_from_db()
        assert quote.quote_status == QuoteStatus.ACCEPTED
        assert quote.accepted_at is not None

    def test_deposito_crea_pago_por_la_mitad(self, customer, admin_user):
        """Caso 22: DEPOSIT → monto = total / 2."""
        order, quote = self._setup(customer, admin_user)
        total_original = quote.total_price
        QuoteService.accept_quote(quote=quote, payment_option="DEPOSIT", user=customer)
        pago = Payment.objects.filter(order=order, payment_type=PaymentType.DEPOSIT).first()
        assert pago is not None
        from decimal import ROUND_HALF_UP

        expected = (total_original / Decimal("2")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        assert pago.amount == expected

    def test_pago_completo_aplica_descuento(self, customer, admin_user):
        """Caso 22 + 27: FULL_PAYMENT aplica descuento y transiciona a FULLY_PAID."""
        order, quote = self._setup(customer, admin_user)
        total_sin_descuento = quote.total_price
        QuoteService.accept_quote(quote=quote, payment_option="FULL_PAYMENT", user=customer)
        quote.refresh_from_db()
        order.refresh_from_db()
        assert quote.discount_amount > Decimal("0.00")
        assert quote.total_price < total_sin_descuento
        assert order.status == OrderStatus.FULLY_PAID

    def test_deposito_transiciona_a_pending_deposit(self, customer, admin_user):
        """Caso 22: DEPOSIT transiciona a PENDING_DEPOSIT."""
        order, quote = self._setup(customer, admin_user)
        QuoteService.accept_quote(quote=quote, payment_option="DEPOSIT", user=customer)
        order.refresh_from_db()
        assert order.status == OrderStatus.PENDING_DEPOSIT

    def test_lanza_error_si_no_es_pending(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.QUOTED)
        quote = _make_quote_direct(order, admin_user, status=QuoteStatus.ACCEPTED)
        with pytest.raises(ValueError, match="PENDING"):
            QuoteService.accept_quote(quote=quote, payment_option="DEPOSIT", user=customer)

    def test_lanza_error_si_no_es_el_propietario_ni_admin(self, customer, admin_user):
        order, quote = self._setup(customer, admin_user)
        otro_cliente = User.objects.create_user(phone="+529611000099", first_name="Otro")
        with pytest.raises(ValueError, match="propietario"):
            QuoteService.accept_quote(quote=quote, payment_option="DEPOSIT", user=otro_cliente)

    def test_admin_puede_aceptar_en_nombre_del_cliente(self, customer, admin_user):
        # Ningún cliente inicia sesión en el sitio (decisión 2026-10-16) —
        # el admin acepta después de que el cliente confirmó por WhatsApp.
        order, quote = self._setup(customer, admin_user)
        QuoteService.accept_quote(quote=quote, payment_option="DEPOSIT", user=admin_user)
        quote.refresh_from_db()
        assert quote.quote_status == QuoteStatus.ACCEPTED

    def test_crea_evento_quote_accepted(self, customer, admin_user):
        order, quote = self._setup(customer, admin_user)
        QuoteService.accept_quote(quote=quote, payment_option="DEPOSIT", user=customer)
        assert OrderEvent.objects.filter(
            order=order,
            event_type=EventType.QUOTE_ACCEPTED,
        ).exists()

    def test_codigo_de_descuento_reduce_el_total(self, customer, admin_user):
        from django.utils import timezone

        order, quote = self._setup(customer, admin_user)
        total_sin_descuento = quote.total_price
        DiscountCode.objects.create(
            code="BIENVENIDA10",
            discount_type=DiscountType.PERCENTAGE,
            discount_value=Decimal("10.00"),
            min_order_amount=Decimal("0.00"),
            valid_from=timezone.now() - timezone.timedelta(days=1),
            is_active=True,
        )
        QuoteService.accept_quote(
            quote=quote, payment_option="DEPOSIT", user=customer, discount_code="bienvenida10"
        )
        quote.refresh_from_db()
        assert quote.discount_amount > Decimal("0.00")
        assert quote.total_price < total_sin_descuento
        assert DiscountRedemption.objects.filter(order=order, customer=customer).exists()
        assert DiscountCode.objects.get(code="BIENVENIDA10").current_uses == 1

    def test_codigo_de_descuento_se_combina_con_pago_completo(self, customer, admin_user):
        from django.utils import timezone

        order, quote = self._setup(customer, admin_user)
        total_solo_pago_completo = QuoteCalculatorService.calculate(
            weight_grams=quote.weight_grams,
            print_time_hours=quote.print_time_hours,
            priority=order.priority,
            shipping_cost=quote.shipping_cost,
            full_payment_selected=True,
        )["total_price"]
        DiscountCode.objects.create(
            code="EXTRA5",
            discount_type=DiscountType.FIXED_AMOUNT,
            discount_value=Decimal("5.00"),
            min_order_amount=Decimal("0.00"),
            valid_from=timezone.now() - timezone.timedelta(days=1),
            is_active=True,
        )
        QuoteService.accept_quote(
            quote=quote, payment_option="FULL_PAYMENT", user=customer, discount_code="EXTRA5"
        )
        quote.refresh_from_db()
        # El descuento por código se resta después del de pago completo, así
        # que el total final es menor al de solo aplicar el pago completo.
        assert quote.total_price < total_solo_pago_completo

    def test_codigo_de_descuento_invalido_lanza_error(self, customer, admin_user):
        order, quote = self._setup(customer, admin_user)
        with pytest.raises(ValueError, match="no encontrado"):
            QuoteService.accept_quote(
                quote=quote, payment_option="DEPOSIT", user=customer, discount_code="NOEXISTE"
            )
        quote.refresh_from_db()
        assert quote.quote_status == QuoteStatus.PENDING


@pytest.mark.django_db
class TestRejectQuote:
    def _setup(self, customer, admin_user):
        _make_config()
        order = _make_order(customer)
        QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("250.00"),
            print_time_hours=Decimal("12.50"),
            shipping_cost=Decimal("0.00"),
            created_by=admin_user,
        )
        order.refresh_from_db()
        quote = Quote.objects.get(order=order, quote_status=QuoteStatus.PENDING)
        return order, quote

    def test_rechaza_cotizacion_pending(self, customer, admin_user):
        """Caso 23: cliente rechaza cotización."""
        order, quote = self._setup(customer, admin_user)
        QuoteService.reject_quote(quote=quote, user=customer, reason="Muy caro")
        quote.refresh_from_db()
        assert quote.quote_status == QuoteStatus.REJECTED
        assert quote.rejected_at is not None

    def test_pedido_regresa_a_received(self, customer, admin_user):
        order, quote = self._setup(customer, admin_user)
        assert order.status == OrderStatus.QUOTED
        QuoteService.reject_quote(quote=quote, user=customer, reason="Muy caro")
        order.refresh_from_db()
        assert order.status == OrderStatus.RECEIVED

    def test_se_puede_recotizar_tras_rechazo(self, customer, admin_user):
        """El pedido no debe quedar bloqueado para recibir una nueva cotización."""
        order, quote = self._setup(customer, admin_user)
        QuoteService.reject_quote(quote=quote, user=customer, reason="Muy caro")
        order.refresh_from_db()
        new_quote = QuoteService.create_quote(
            order=order,
            weight_grams=Decimal("200.00"),
            print_time_hours=Decimal("10.00"),
            shipping_cost=Decimal("0.00"),
            created_by=admin_user,
        )
        order.refresh_from_db()
        assert order.status == OrderStatus.QUOTED
        assert new_quote.quote_status == QuoteStatus.PENDING

    def test_lanza_error_si_no_es_pending(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.QUOTED)
        quote = _make_quote_direct(order, admin_user, status=QuoteStatus.EXPIRED)
        with pytest.raises(ValueError, match="PENDING"):
            QuoteService.reject_quote(quote=quote, user=customer)

    def test_lanza_error_si_no_es_el_propietario_ni_admin(self, customer, admin_user):
        order, quote = self._setup(customer, admin_user)
        otro_cliente = User.objects.create_user(phone="+529611000098", first_name="Otro")
        with pytest.raises(ValueError, match="propietario"):
            QuoteService.reject_quote(quote=quote, user=otro_cliente)

    def test_admin_puede_rechazar_en_nombre_del_cliente(self, customer, admin_user):
        order, quote = self._setup(customer, admin_user)
        QuoteService.reject_quote(quote=quote, user=admin_user, reason="El cliente avisó por WhatsApp")
        quote.refresh_from_db()
        assert quote.quote_status == QuoteStatus.REJECTED

    def test_crea_evento_quote_rejected(self, customer, admin_user):
        order, quote = self._setup(customer, admin_user)
        QuoteService.reject_quote(quote=quote, user=customer, reason="No me gusta el precio")
        assert OrderEvent.objects.filter(
            order=order,
            event_type=EventType.QUOTE_REJECTED,
        ).exists()


@pytest.mark.django_db
class TestExpireQuote:
    def test_expira_cotizacion_pending(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.QUOTED)
        quote = _make_quote_direct(order, admin_user, status=QuoteStatus.PENDING)
        QuoteService.expire_quote(quote=quote, admin=admin_user)
        quote.refresh_from_db()
        assert quote.quote_status == QuoteStatus.EXPIRED

    def test_pedido_regresa_a_received(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.QUOTED)
        quote = _make_quote_direct(order, admin_user, status=QuoteStatus.PENDING)
        QuoteService.expire_quote(quote=quote, admin=admin_user)
        order.refresh_from_db()
        assert order.status == OrderStatus.RECEIVED

    def test_lanza_error_si_no_es_pending(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.QUOTED)
        quote = _make_quote_direct(order, admin_user, status=QuoteStatus.ACCEPTED)
        with pytest.raises(ValueError, match="PENDING"):
            QuoteService.expire_quote(quote=quote, admin=admin_user)

    def test_crea_evento_status_changed(self, customer, admin_user):
        order = _make_order(customer, status=OrderStatus.QUOTED)
        quote = _make_quote_direct(order, admin_user, status=QuoteStatus.PENDING)
        QuoteService.expire_quote(quote=quote, admin=admin_user)
        assert OrderEvent.objects.filter(
            order=order,
            event_type=EventType.STATUS_CHANGED,
        ).exists()


@pytest.mark.django_db
class TestProfitabilityReportService:
    @staticmethod
    def _delivered(order):
        Order.objects.filter(pk=order.pk).update(status="DELIVERED")

    def test_agrupa_por_impresora(self, customer, admin_user):
        printer = Printer.objects.create(name="Ender 3", brand="Creality", power_watts=220)
        for _ in range(2):
            order = _make_order(customer)
            quote = _make_quote_direct(order, admin_user, status=QuoteStatus.ACCEPTED)
            quote.printer = printer
            quote.save(update_fields=["printer"])
            self._delivered(order)

        row = ProfitabilityReportService.by_printer()[0]
        assert row["printer_name"] == "Creality Ender 3"
        assert row["quotes_count"] == 2
        assert row["total_revenue"] == Decimal("872.96")
        # ganancia real = (436.48 − 0 IVA − 335.75 costo) × 2
        assert row["total_profit"] == Decimal("201.46")
        assert row["total_print_hours"] == Decimal("25.00")
        assert row["profit_per_hour"] == Decimal("8.06")

    def test_ganancia_real_descuenta_iva_y_descuentos(self, customer, admin_user):
        order = _make_order(customer)
        quote = _make_quote_direct(order, admin_user, status=QuoteStatus.ACCEPTED)
        # Se aceptó con descuento: se cobraron 400 con 40 de IVA → 360 − 335.75 = 24.25
        Quote.objects.filter(pk=quote.pk).update(total_price=Decimal("400.00"), tax_amount=Decimal("40.00"))
        self._delivered(order)
        row = ProfitabilityReportService.by_printer()[0]
        assert row["total_revenue"] == Decimal("360.00")
        assert row["total_profit"] == Decimal("24.25")

    def test_cotizacion_sin_impresora_cae_en_bucket_sin_impresora(self, customer, admin_user):
        order = _make_order(customer)
        _make_quote_direct(order, admin_user, status=QuoteStatus.ACCEPTED)
        self._delivered(order)
        results = ProfitabilityReportService.by_printer()
        assert results[0]["printer_id"] is None
        assert results[0]["printer_name"] == "Sin impresora"

    def test_solo_aceptadas_de_pedidos_entregados_no_eliminados(self, customer, admin_user):
        pending, rejected, not_delivered, deleted = (_make_order(customer) for _ in range(4))
        _make_quote_direct(pending, admin_user, status=QuoteStatus.PENDING)
        _make_quote_direct(rejected, admin_user, status=QuoteStatus.REJECTED)
        _make_quote_direct(not_delivered, admin_user, status=QuoteStatus.ACCEPTED)
        _make_quote_direct(deleted, admin_user, status=QuoteStatus.ACCEPTED)
        for o in (pending, rejected, deleted):
            self._delivered(o)
        Order.objects.filter(pk=deleted.pk).update(is_deleted=True)
        assert ProfitabilityReportService.by_printer() == []

    def test_calcula_margen_porcentual(self, customer, admin_user):
        order = _make_order(customer)
        _make_quote_direct(order, admin_user, status=QuoteStatus.ACCEPTED)
        self._delivered(order)
        # 100.73 / 436.48 * 100 = 23.076... redondeado a 23.1
        assert ProfitabilityReportService.by_printer()[0]["margin_percentage"] == Decimal("23.1")


@pytest.mark.django_db
def test_finish_levels_scale_consumables_and_waste() -> None:
    """Niveles 0–1 sin consumibles; 2/3/4 ×1/×2/×3; 3 y 4 suman 10% de merma."""
    config = _make_config()

    def calc(level: int) -> dict:
        return QuoteCalculatorService.calculate(
            weight_grams=Decimal("100"), print_time_hours=Decimal("1"), priority="NORMAL",
            shipping_cost=Decimal("0"), full_payment_selected=False, config=config, finish_level=level,
        )

    rate = config.post_processing_cost_per_gram * 100
    assert calc(0)["post_processing_cost"] == calc(1)["post_processing_cost"] == Decimal("0.00")
    assert calc(2)["post_processing_cost"] == round(rate, 2)
    assert calc(4)["post_processing_cost"] == round(rate * 3, 2)
    assert calc(3)["risk_cost"] > calc(2)["risk_cost"]
    with pytest.raises(ValueError):
        calc(5)


def test_piece_rows_split_price_by_weight_and_add_up_exactly() -> None:
    """El reparto del total entre piezas siempre suma el precio exacto."""
    from apps.quotes.pdf_service import QuotePDFService

    items = [
        {"name": "Charola 25 cm", "quantity": 1, "grams": "115"},
        {"name": "Charola 18 cm", "quantity": 2, "grams": "60"},
    ]
    rows = QuotePDFService._piece_rows(items, Decimal("381.00"), "Bandeja", "", show_grams=False)
    totals = [Decimal(r[4].replace("$", "").replace(",", "")) for r in rows]
    assert sum(totals) == Decimal("381.00")
    assert totals[0] > totals[1] / 2  # la grande vale más que cada chica

    # Sin gramos se reparte por cantidad; sin piezas queda un solo renglón.
    rows = QuotePDFService._piece_rows(
        [{"name": "A", "quantity": 1, "grams": None}, {"name": "B", "quantity": 2, "grams": None}],
        Decimal("100.00"), "X", "", show_grams=False,
    )
    assert sum(Decimal(r[4].replace("$", "")) for r in rows) == Decimal("100.00")
    assert len(QuotePDFService._piece_rows([], Decimal("50"), "X", "", show_grams=False)) == 1
