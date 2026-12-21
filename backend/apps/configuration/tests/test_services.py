"""Tests de ConfigurationService y selectors para LaborTaskType."""

from decimal import Decimal

import pytest
from rest_framework import serializers

from apps.configuration import selectors
from apps.configuration.models import LaborTaskType, Printer
from apps.configuration.services import ConfigurationService


@pytest.mark.django_db
class TestLaborTaskTypeService:
    def test_create_labor_task_type(self):
        task_type = ConfigurationService.create_labor_task_type(
            {"name": "Post-procesado", "display_order": 0, "is_active": True}
        )
        assert task_type.id is not None
        assert LaborTaskType.objects.filter(name="Post-procesado").exists()

    def test_update_labor_task_type(self):
        task_type = LaborTaskType.objects.create(name="Empaque")
        updated = ConfigurationService.update_labor_task_type(str(task_type.id), {"name": "Empaque premium"})
        assert updated.name == "Empaque premium"

    def test_update_inexistente_lanza_error(self):
        import uuid

        with pytest.raises(ValueError, match="no encontrada"):
            ConfigurationService.update_labor_task_type(str(uuid.uuid4()), {"name": "X"})

    def test_delete_labor_task_type(self):
        task_type = LaborTaskType.objects.create(name="Soporte al cliente")
        ConfigurationService.delete_labor_task_type(str(task_type.id))
        assert not LaborTaskType.objects.filter(id=task_type.id).exists()

    def test_delete_inexistente_lanza_error(self):
        import uuid

        with pytest.raises(ValueError, match="no encontrada"):
            ConfigurationService.delete_labor_task_type(str(uuid.uuid4()))


@pytest.mark.django_db
class TestPrinterDepreciationFields:
    """purchase_cost/estimated_lifetime_hours son opcionales, para depreciación."""

    def test_create_printer_sin_datos_de_depreciacion(self):
        printer = ConfigurationService.create_printer({"name": "X1C", "power_watts": 200})
        assert printer.purchase_cost is None
        assert printer.estimated_lifetime_hours is None

    def test_create_printer_con_datos_de_depreciacion(self):
        printer = ConfigurationService.create_printer(
            {
                "name": "X1C",
                "power_watts": 200,
                "purchase_cost": Decimal("12000.00"),
                "estimated_lifetime_hours": 5000,
            }
        )
        assert printer.purchase_cost == Decimal("12000.00")
        assert printer.estimated_lifetime_hours == 5000

    def test_update_printer_agrega_datos_de_depreciacion(self):
        printer = Printer.objects.create(name="X1C", power_watts=200)
        updated = ConfigurationService.update_printer(
            str(printer.id), {"purchase_cost": Decimal("9500.00"), "estimated_lifetime_hours": 4000}
        )
        assert updated.purchase_cost == Decimal("9500.00")
        assert updated.estimated_lifetime_hours == 4000


@pytest.mark.django_db
class TestLaborTaskTypeSelectors:
    def test_get_all_labor_task_types(self):
        LaborTaskType.objects.create(name="Activa", is_active=True)
        LaborTaskType.objects.create(name="Inactiva", is_active=False)
        assert selectors.get_all_labor_task_types().count() == 2

    def test_get_active_labor_task_types_filtra_inactivas(self):
        LaborTaskType.objects.create(name="Activa", is_active=True)
        LaborTaskType.objects.create(name="Inactiva", is_active=False)
        activos = selectors.get_all_labor_task_types(active_only=True)
        assert activos.count() == 1
        assert activos.first().name == "Activa"

    def test_get_labor_task_type_by_id(self):
        task_type = LaborTaskType.objects.create(name="Post-procesado")
        found = selectors.get_labor_task_type_by_id(str(task_type.id))
        assert found is not None
        assert found.id == task_type.id


def test_whatsapp_number_normalizes_to_ten_digits() -> None:
    """Acepta espacios y +52; guarda 10 dígitos; rechaza números incompletos."""
    from apps.configuration.serializers import BusinessConfigSerializer

    serializer = BusinessConfigSerializer()
    assert serializer.validate_whatsapp_number("+52 961 693 0101") == "9616930101"
    assert serializer.validate_whatsapp_number("961-693-0101") == "9616930101"
    assert serializer.validate_whatsapp_number("") == ""
    with pytest.raises(serializers.ValidationError):
        serializer.validate_whatsapp_number("961 693")
