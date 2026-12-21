"""
Servicios para la app faq.
"""

from .models import FAQ

# Mismas etiquetas en español que frontend/src/utils/formatters.ts — el
# backend no puede importar ese archivo TS, así que se replican aquí (mismo
# patrón ya usado en quotes/pdf_service.py).
ORDER_STATUS_LABELS_ES = {
    "RECEIVED": "Recibido",
    "PENDING_ANALYSIS": "Pendiente de análisis",
    "QUOTED": "Cotizado",
    "APPROVED": "Aprobado",
    "PENDING_DEPOSIT": "Pendiente de anticipo",
    "DEPOSIT_PAID": "Anticipo pagado",
    "PRINTING": "En impresión",
    "POST_PROCESSING": "En postprocesado",
    "READY": "Listo",
    "PENDING_BALANCE": "Pendiente de saldo",
    "FULLY_PAID": "Pagado completo",
    "DELIVERED": "Entregado",
    "CANCELLED": "Cancelado",
}

# Mismos puntos que frontend/src/views/PoliciesView.vue — no hay modelo de
# "políticas" en BD (esa vista es contenido estático), así que se resume
# aquí a mano para dárselo de contexto al bot. Si el texto de esa vista
# cambia, actualizar también este resumen.
POLICIES_SUMMARY = """
Políticas y restricciones de Tonko:
- Precios sujetos a cambio sin previo aviso (dependen de costo de material y tarifa eléctrica). Una cotización ya emitida es válida 7 días.
- Tiempos de producción son estimados, no garantizados.
- El cliente es responsable de la precisión de los archivos/modelos que entrega; no hay responsabilidad por errores de diseño en archivos del cliente.
- El color final puede variar ligeramente según el lote de material.
- El anticipo debe cubrirse dentro de 72 horas de aceptada la cotización o el pedido se cancela automáticamente.
- Reembolsos según etapa: antes de laminar 100%, después de laminar (antes de imprimir) 70%, durante impresión o pedido terminado 0%, cancelación automática por falta de anticipo 100%.
- Métodos de pago: transferencia bancaria y efectivo. Sin pago por tarjeta ni gateway de pago.
""".strip()






class FAQService:
    @staticmethod
    def create_faq(data: dict) -> FAQ:
        """Crea una nueva FAQ."""
        return FAQ.objects.create(
            question=data["question"],
            answer=data["answer"],
            display_order=data.get("display_order", 0),
            is_active=data.get("is_active", True),
        )

    @staticmethod
    def update_faq(faq: FAQ, data: dict) -> FAQ:
        """Actualiza una FAQ existente."""
        faq.question = data["question"]
        faq.answer = data["answer"]
        faq.display_order = data.get("display_order", faq.display_order)
        faq.is_active = data.get("is_active", faq.is_active)
        faq.save(update_fields=["question", "answer", "display_order", "is_active", "updated_at"])
        return faq

    @staticmethod
    def delete_faq(faq: FAQ) -> None:
        """Elimina una FAQ (hard delete — no es entidad crítica)."""
        faq.delete()
