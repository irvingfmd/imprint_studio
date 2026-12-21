"""
Servicios para la app configuration.
Toda la lógica de actualización de configuración vive aquí.
"""

from decimal import Decimal

from django.db import transaction

from . import selectors
from .models import BusinessConfig, ClientTier, BusinessHours, Holiday, LaborTaskType, PaymentInstructions, Printer


class ConfigurationService:
    @staticmethod
    @transaction.atomic
    def update_business_config(data: dict) -> BusinessConfig:
        """Actualiza la configuración activa del negocio."""
        config = selectors.get_active_business_config()
        if not config:
            raise ValueError("No existe configuración activa.")

        for field, value in data.items():
            setattr(config, field, value)
        config.save()
        return config

    @staticmethod
    @transaction.atomic
    def update_business_hours(weekday: int, data: dict) -> BusinessHours:
        """Actualiza el horario de un día específico de la semana."""
        hours = selectors.get_business_hours_by_weekday(weekday)
        if not hours:
            raise ValueError(f"No existe horario para el día {weekday}.")

        for field, value in data.items():
            setattr(hours, field, value)
        hours.save()
        return hours

    @staticmethod
    @transaction.atomic
    def create_holiday(data: dict) -> Holiday:
        """Crea un día festivo."""
        if Holiday.objects.filter(holiday_date=data["holiday_date"]).exists():
            raise ValueError("Ya existe un día festivo para esa fecha.")
        return Holiday.objects.create(**data)

    @staticmethod
    @transaction.atomic
    def delete_holiday(holiday_id: str) -> None:
        """Elimina un día festivo."""
        holiday = selectors.get_holiday_by_id(holiday_id)
        if not holiday:
            raise ValueError("Día festivo no encontrado.")
        holiday.delete()

    @staticmethod
    @transaction.atomic
    def update_payment_instructions(data: dict) -> PaymentInstructions:
        """Actualiza las instrucciones de pago activas."""
        instructions = selectors.get_active_payment_instructions()
        if not instructions:
            raise ValueError("No existen instrucciones de pago activas.")

        for field, value in data.items():
            setattr(instructions, field, value)
        instructions.save()
        return instructions

    @staticmethod
    @transaction.atomic
    def create_printer(data: dict) -> Printer:
        """Crea una nueva impresora en el catálogo."""
        return Printer.objects.create(**data)

    @staticmethod
    @transaction.atomic
    def update_printer(printer_id: str, data: dict) -> Printer:
        """Actualiza los datos de una impresora."""
        printer = selectors.get_printer_by_id(printer_id)
        if not printer:
            raise ValueError("Impresora no encontrada.")
        for field, value in data.items():
            setattr(printer, field, value)
        printer.save()
        return printer

    @staticmethod
    @transaction.atomic
    def delete_printer(printer_id: str) -> None:
        """Elimina una impresora del catálogo."""
        printer = selectors.get_printer_by_id(printer_id)
        if not printer:
            raise ValueError("Impresora no encontrada.")
        printer.delete()

    @staticmethod
    @transaction.atomic
    def create_labor_task_type(data: dict) -> LaborTaskType:
        """Crea una nueva categoría de mano de obra."""
        return LaborTaskType.objects.create(**data)

    @staticmethod
    @transaction.atomic
    def update_labor_task_type(task_type_id: str, data: dict) -> LaborTaskType:
        """Actualiza una categoría de mano de obra."""
        task_type = selectors.get_labor_task_type_by_id(task_type_id)
        if not task_type:
            raise ValueError("Categoría de mano de obra no encontrada.")
        for field, value in data.items():
            setattr(task_type, field, value)
        task_type.save()
        return task_type

    @staticmethod
    @transaction.atomic
    def delete_labor_task_type(task_type_id: str) -> None:
        """Elimina una categoría de mano de obra (hard delete — no es entidad crítica)."""
        task_type = selectors.get_labor_task_type_by_id(task_type_id)
        if not task_type:
            raise ValueError("Categoría de mano de obra no encontrada.")
        task_type.delete()


def tier_margins(config: BusinessConfig | None) -> list[dict]:
    """
    Tipos de cliente activos con su margen — la única fuente para cotizar,
    catálogo y calculadora pública. Sin tipos capturados, un solo "Público"
    con el margen default de Configuración.
    """
    tiers = [
        {"id": str(t.id), "name": t.name, "margin": t.margin_percentage}
        for t in ClientTier.objects.filter(is_active=True)
    ]
    if tiers:
        return tiers
    default = config.profit_margin_percentage if config else Decimal("200")
    return [{"id": None, "name": "Público", "margin": default}]
