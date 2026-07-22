"""
Servicio para generar PDFs de cotizaciones.
"""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from apps.quotes.models import Quote


class QuotePDFService:
    """
    Genera un PDF con el desglose de una cotización.
    """

    # Paleta de colores
    COLOR_PRIMARY = colors.HexColor("#1E3A5F")
    COLOR_ACCENT = colors.HexColor("#2563EB")
    COLOR_LIGHT = colors.HexColor("#EFF6FF")
    COLOR_BORDER = colors.HexColor("#BFDBFE")
    COLOR_TEXT = colors.HexColor("#1F2937")
    COLOR_MUTED = colors.HexColor("#6B7280")

    # Etiquetas en español para los TextChoices que se muestran tal cual en el PDF.
    # Replican las mismas etiquetas de frontend/src/utils/formatters.ts — el backend
    # no puede importar ese archivo TS, así que se mantienen espejo aquí.
    REQUEST_TYPE_LABELS = {
        "REFERENCE": "Por referencia",
        "PRINTABLE_FILE": "Archivo 3D",
        "WEB_MODEL": "Enlace web",
    }
    PRIORITY_LABELS = {
        "NORMAL": "Normal",
        "URGENT": "Urgente",
        "EXPRESS": "Express",
    }
    DELIVERY_METHOD_LABELS = {
        "PICKUP": "Recolección personal",
        "SHIPPING": "Envío a domicilio",
    }
    QUOTE_STATUS_LABELS = {
        "PENDING": "Pendiente",
        "ACCEPTED": "Aceptada",
        "REJECTED": "Rechazada",
        "EXPIRED": "Vencida",
    }

    @classmethod
    def generate(cls, quote: Quote, viewer_is_admin: bool = False) -> bytes:
        buffer = BytesIO()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=2 * cm,
            rightMargin=2 * cm,
            topMargin=1.5 * cm,
            bottomMargin=1.5 * cm,
        )

        styles = getSampleStyleSheet()
        elements = []

        # --- Encabezado ---
        elements += cls._build_header(styles, quote)
        elements.append(Spacer(1, 0.5 * cm))

        # --- Info del pedido ---
        elements += cls._build_order_info(styles, quote)
        elements.append(Spacer(1, 0.5 * cm))

        # --- Desglose de costos ---
        elements += cls._build_cost_breakdown(styles, quote, viewer_is_admin)
        elements.append(Spacer(1, 0.4 * cm))

        # --- Opciones de pago ---
        elements += cls._build_payment_options(styles, quote)
        elements.append(Spacer(1, 0.5 * cm))

        # --- Pie de página ---
        elements.append(KeepTogether(cls._build_footer(styles)))

        doc.build(elements)
        return buffer.getvalue()

    @classmethod
    def _build_header(cls, styles, quote: Quote) -> list:
        title_style = ParagraphStyle(
            "Title",
            parent=styles["Normal"],
            fontSize=22,
            leading=26,  # el estilo "Normal" hereda leading=12, insuficiente para 22pt y provoca traslape con la línea siguiente
            textColor=cls.COLOR_PRIMARY,
            fontName="Helvetica-Bold",
            spaceAfter=2,
        )
        subtitle_style = ParagraphStyle(
            "Subtitle",
            parent=styles["Normal"],
            fontSize=10,
            leading=13,
            textColor=cls.COLOR_MUTED,
        )
        quote_num_style = ParagraphStyle(
            "QuoteNum",
            parent=styles["Normal"],
            fontSize=10,
            leading=13,
            textColor=cls.COLOR_MUTED,
            alignment=2,  # derecha
        )

        date_str = quote.created_at.strftime("%d/%m/%Y")
        quote_short = str(quote.id)[:8].upper()

        header_data = [
            [
                [
                    Paragraph("IMPRINT Studio", title_style),
                    Paragraph("Tuxtla Gutiérrez, Chiapas", subtitle_style),
                ],
                [
                    Paragraph(f"COTIZACIÓN #{quote_short}", quote_num_style),
                    Paragraph(f"Fecha: {date_str}", quote_num_style),
                    Paragraph(
                        f"Estado: {cls.QUOTE_STATUS_LABELS.get(quote.quote_status, quote.quote_status)}",
                        quote_num_style,
                    ),
                ],
            ]
        ]

        header_table = Table(header_data, colWidths=["60%", "40%"])
        header_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LINEBELOW", (0, 0), (-1, 0), 1.5, cls.COLOR_ACCENT),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                ]
            )
        )

        return [header_table]

    @classmethod
    def _build_order_info(cls, styles, quote: Quote) -> list:
        section_style = ParagraphStyle(
            "Section",
            parent=styles["Normal"],
            fontSize=11,
            fontName="Helvetica-Bold",
            textColor=cls.COLOR_PRIMARY,
            spaceBefore=6,
            spaceAfter=4,
        )
        label_style = ParagraphStyle(
            "Label",
            parent=styles["Normal"],
            fontSize=9,
            textColor=cls.COLOR_MUTED,
        )
        value_style = ParagraphStyle(
            "Value",
            parent=styles["Normal"],
            fontSize=9,
            textColor=cls.COLOR_TEXT,
        )

        order = quote.order
        customer = order.customer

        info_data = [
            [Paragraph("Pedido", label_style), Paragraph(order.title, value_style)],
            [
                Paragraph("Cliente", label_style),
                Paragraph(f"{customer.first_name} {customer.last_name}".strip(), value_style),
            ],
            [
                Paragraph("Tipo", label_style),
                Paragraph(cls.REQUEST_TYPE_LABELS.get(order.request_type, order.request_type), value_style),
            ],
            [
                Paragraph("Prioridad", label_style),
                Paragraph(cls.PRIORITY_LABELS.get(order.priority, order.priority), value_style),
            ],
            [
                Paragraph("Entrega", label_style),
                Paragraph(cls.DELIVERY_METHOD_LABELS.get(order.delivery_method, order.delivery_method), value_style),
            ],
            [Paragraph("Peso (g)", label_style), Paragraph(f"{quote.weight_grams:,.2f}", value_style)],
            [Paragraph("Tiempo impresión (h)", label_style), Paragraph(f"{quote.print_time_hours:,.2f}", value_style)],
        ]

        info_table = Table(info_data, colWidths=["35%", "65%"])
        info_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), cls.COLOR_LIGHT),
                    ("GRID", (0, 0), (-1, -1), 0.5, cls.COLOR_BORDER),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )

        return [Paragraph("Información del pedido", section_style), info_table]

    @classmethod
    def _build_cost_breakdown(cls, styles, quote: Quote, viewer_is_admin: bool) -> list:
        section_style = ParagraphStyle(
            "Section",
            parent=styles["Normal"],
            fontSize=11,
            fontName="Helvetica-Bold",
            textColor=cls.COLOR_PRIMARY,
            spaceBefore=6,
            spaceAfter=4,
        )

        def row(label: str, value) -> list:
            return [label, f"${value:,.2f} MXN"]

        if viewer_is_admin:
            # Copia interna: desglose completo de costeo, incluida la ganancia.
            data = [
                ["Concepto", "Monto"],
                row("Material", quote.material_cost),
                row("Energía", quote.energy_cost),
                row("Mano de obra", quote.labor_cost),
                row("Postprocesado", quote.post_processing_cost),
                row("Empaque", quote.packaging_cost),
                row("Riesgo / fallos", quote.risk_cost),
                row("Depreciación", quote.depreciation_cost),
                row("Envío", quote.shipping_cost),
                row("Subtotal", quote.subtotal),
                row("Ganancia", quote.profit_amount),
            ]
        else:
            # Copia del cliente: nunca desglose de costos internos ni margen de
            # ganancia — solo el precio de venta (subtotal antes de descuento e
            # IVA), el descuento si aplica, el IVA y el total, como cualquier
            # factura. quote.total_price ya refleja el descuento aplicado (ver
            # QuoteService.accept_quote), así que se suma de vuelta para mostrar
            # el subtotal previo al descuento.
            subtotal_before_discount = quote.total_price - quote.tax_amount + quote.discount_amount
            data = [
                ["Concepto", "Monto"],
                row("Subtotal", subtotal_before_discount),
            ]

        if quote.discount_amount > 0:
            data.append(["Descuento (pago total)", f"-${quote.discount_amount:,.2f} MXN"])

        if quote.tax_amount > 0:
            data.append(["IVA", f"${quote.tax_amount:,.2f} MXN"])

        # Fila de total
        data.append(["TOTAL", f"${quote.total_price:,.2f} MXN"])

        col_widths = ["70%", "30%"]
        table = Table(data, colWidths=col_widths)

        n = len(data)
        table.setStyle(
            TableStyle(
                [
                    # Encabezado
                    ("BACKGROUND", (0, 0), (-1, 0), cls.COLOR_PRIMARY),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 10),
                    # Filas alternas
                    *[("BACKGROUND", (0, i), (-1, i), cls.COLOR_LIGHT) for i in range(2, n - 1, 2)],
                    # Grid
                    ("GRID", (0, 0), (-1, -1), 0.5, cls.COLOR_BORDER),
                    ("FONTSIZE", (0, 1), (-1, -1), 9),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                    ("RIGHTPADDING", (1, 0), (1, -1), 8),
                    # Fila total
                    ("BACKGROUND", (0, n - 1), (-1, n - 1), cls.COLOR_ACCENT),
                    ("TEXTCOLOR", (0, n - 1), (-1, n - 1), colors.white),
                    ("FONTNAME", (0, n - 1), (-1, n - 1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, n - 1), (-1, n - 1), 11),
                ]
            )
        )

        title = "Desglose de costos" if viewer_is_admin else "Total de tu cotización"
        return [Paragraph(title, section_style), table]

    @classmethod
    def _build_payment_options(cls, styles, quote: Quote) -> list:
        section_style = ParagraphStyle(
            "Section",
            parent=styles["Normal"],
            fontSize=11,
            fontName="Helvetica-Bold",
            textColor=cls.COLOR_PRIMARY,
            spaceBefore=6,
            spaceAfter=4,
        )
        note_style = ParagraphStyle(
            "Note",
            parent=styles["Normal"],
            fontSize=8,
            textColor=cls.COLOR_MUTED,
            spaceAfter=2,
        )

        from decimal import ROUND_HALF_UP, Decimal

        total = quote.total_price
        deposit = (total / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        # Usar el porcentaje del snapshot para que coincida con lo que vería el cliente.
        try:
            discount_pct = quote.snapshot.full_payment_discount_percentage / Decimal("100")
        except Exception:
            discount_pct = Decimal("0.05")
        full_with_discount = (total * (1 - discount_pct)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        data = [
            ["Opción", "Anticipo", "Saldo al entregar", "Total"],
            [
                "50% Anticipo + 50% Entrega",
                f"${deposit:,.2f}",
                f"${deposit:,.2f}",
                f"${total:,.2f}",
            ],
            [
                "100% Anticipado (5% descuento)",
                f"${full_with_discount:,.2f}",
                "—",
                f"${full_with_discount:,.2f}",
            ],
        ]

        table = Table(data, colWidths=["40%", "20%", "20%", "20%"])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), cls.COLOR_PRIMARY),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, cls.COLOR_BORDER),
                    ("BACKGROUND", (0, 2), (-1, 2), cls.COLOR_LIGHT),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                    ("RIGHTPADDING", (1, 0), (-1, -1), 8),
                ]
            )
        )

        return [
            Paragraph("Opciones de pago", section_style),
            table,
            Spacer(1, 0.3 * cm),
            Paragraph(
                "* El anticipo debe realizarse en un plazo máximo de 72 horas para iniciar producción.", note_style
            ),
            Paragraph("* Métodos de pago: transferencia bancaria o efectivo.", note_style),
        ]

    @classmethod
    def generate_public_estimate(cls, data: dict) -> bytes:
        """
        PDF de la calculadora pública (cotizador exprés): nada de esto viene
        de un Quote real en BD — son los mismos números que el visitante ya
        ve en pantalla, capturados a mano. No hay `Quote`/`order` de por
        medio, así que no reutiliza `generate()`.
        """
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=2 * cm,
            rightMargin=2 * cm,
            topMargin=1.5 * cm,
            bottomMargin=1.5 * cm,
        )
        styles = getSampleStyleSheet()
        elements = []

        title_style = ParagraphStyle(
            "Title", parent=styles["Normal"], fontSize=22, leading=26,
            textColor=cls.COLOR_PRIMARY, fontName="Helvetica-Bold", spaceAfter=2,
        )
        subtitle_style = ParagraphStyle(
            "Subtitle", parent=styles["Normal"], fontSize=10, leading=13, textColor=cls.COLOR_MUTED,
        )
        section_style = ParagraphStyle(
            "Section", parent=styles["Normal"], fontSize=11, fontName="Helvetica-Bold",
            textColor=cls.COLOR_PRIMARY, spaceBefore=6, spaceAfter=4,
        )
        note_style = ParagraphStyle(
            "Note", parent=styles["Normal"], fontSize=8, textColor=cls.COLOR_MUTED, spaceAfter=2,
        )

        # El nombre del proyecto y los nombres de "otros costos" los escribe
        # un visitante anónimo — Paragraph interpreta su contenido como
        # marcado tipo XML, así que todo texto libre se escapa antes de
        # envolverlo, o un "<"/"&" suelto rompería la generación del PDF.
        project_label = escape(data["project_name"]) or "Cotización exprés"
        header_table = Table(
            [[
                [Paragraph("IMPRINT Studio", title_style), Paragraph("Tuxtla Gutiérrez, Chiapas", subtitle_style)],
                [
                    Paragraph(project_label, subtitle_style),
                    Paragraph(f"Cantidad: {data['quantity']} pieza(s)", subtitle_style),
                ],
            ]],
            colWidths=["60%", "40%"],
        )
        header_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                    ("FONTSIZE", (1, 0), (1, 0), 9),
                    ("TEXTCOLOR", (1, 0), (1, 0), cls.COLOR_MUTED),
                    ("LINEBELOW", (0, 0), (-1, 0), 1.5, cls.COLOR_ACCENT),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                ]
            )
        )
        elements.append(header_table)
        elements.append(Spacer(1, 0.5 * cm))

        # Desglose de costos que el visitante ya vio en pantalla.
        rows = [["Concepto", "Monto"]]
        for line in data["lines"]:
            rows.append([escape(line["label"]), f"${line['amount']:,.2f} MXN"])
        rows.append(["Subtotal", f"${data['subtotal']:,.2f} MXN"])
        rows.append([f"Margen de ganancia ({data['margin_percentage']:,.0f}%)", f"${data['margin_amount']:,.2f} MXN"])
        if data["tax_amount"] > 0:
            rows.append([f"Impuestos ({data['tax_percentage']:,.0f}%)", f"${data['tax_amount']:,.2f} MXN"])
        rows.append(["TOTAL POR PIEZA", f"${data['client_total_per_piece']:,.2f} MXN"])
        if data["quantity"] > 1:
            rows.append([f"TOTAL ({data['quantity']} piezas)", f"${data['client_total_batch']:,.2f} MXN"])

        n = len(rows)
        table = Table(rows, colWidths=["70%", "30%"])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), cls.COLOR_PRIMARY),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 10),
                    *[("BACKGROUND", (0, i), (-1, i), cls.COLOR_LIGHT) for i in range(2, n - 1, 2)],
                    ("GRID", (0, 0), (-1, -1), 0.5, cls.COLOR_BORDER),
                    ("FONTSIZE", (0, 1), (-1, -1), 9),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                    ("RIGHTPADDING", (1, 0), (1, -1), 8),
                    ("BACKGROUND", (0, n - 1), (-1, n - 1), cls.COLOR_ACCENT),
                    ("TEXTCOLOR", (0, n - 1), (-1, n - 1), colors.white),
                    ("FONTNAME", (0, n - 1), (-1, n - 1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, n - 1), (-1, n - 1), 11),
                ]
            )
        )
        elements.append(Paragraph("Total de tu cotización", section_style))
        elements.append(table)
        elements.append(Spacer(1, 0.4 * cm))

        if data["shipping_note"]:
            elements.append(Paragraph(f"Envío: {data['shipping_note']}", note_style))
            elements.append(Spacer(1, 0.3 * cm))

        elements.append(
            KeepTogether(
                [
                    HRFlowable(width="100%", thickness=0.75, color=cls.COLOR_BORDER, spaceAfter=6),
                    Paragraph(
                        "Este es un estimado que tú mismo capturaste en la calculadora — no es una "
                        "cotización oficial de un pedido en Imprint Studio.",
                        note_style,
                    ),
                ]
            )
        )

        doc.build(elements)
        return buffer.getvalue()

    @classmethod
    def _build_footer(cls, styles) -> list:
        footer_style = ParagraphStyle(
            "Footer",
            parent=styles["Normal"],
            fontSize=8,
            textColor=cls.COLOR_MUTED,
            alignment=1,  # centrado
        )

        return [
            HRFlowable(width="100%", thickness=0.75, color=cls.COLOR_BORDER, spaceAfter=6),
            Paragraph(
                "IMPRINT Studio · Tuxtla Gutiérrez, Chiapas, México · imprintstudio.com",
                footer_style,
            ),
            Paragraph(
                "Esta cotización tiene una vigencia de 7 días a partir de su emisión.",
                footer_style,
            ),
        ]
