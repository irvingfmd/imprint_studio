"""
Servicio para generar PDFs de cotizaciones.

Diseño (ejemplos del dueño, 2026-11-18, con identidad Tonko): papel blanco con cortes
coral en las esquinas y el ajolote tenue como marca de agua → logo + barra coral +
contacto, título grande en cobalto → Para / Fechas / bloque cobalto con el total →
tabla con encabezado cobalto y renglones separados por líneas finas → totales con el
total final en bloque cobalto → opciones de pago → términos → pie "Gracias por tu
preferencia".
"""

from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.configuration.models import BusinessConfig, PaymentInstructions
from apps.production.services import delivery_business_days
from apps.quotes.models import Quote
from core.phone import format_mx_phone

_LOGO_PATH = Path(__file__).parent / "assets" / "logo-color.png"
_LOGO_TAG = f'<img src="{_LOGO_PATH}" width="42" height="22" valign="middle"/>&nbsp;'
# Ajolote al 7% de opacidad (generado de logo-color.png) para la esquina inferior derecha.
_WATERMARK_PATH = Path(__file__).parent / "assets" / "logo-watermark.png"

_PAGE_W, _PAGE_H = A4
_MARGIN = 1.8 * cm
_CONTENT_WIDTH = _PAGE_W - 2 * _MARGIN - 12  # el Frame de ReportLab trae 6 pt de relleno por lado
_FOOTER_H = 1.9 * cm  # banda de contacto + agradecimiento
_BAND_H = 0.9 * cm  # banda cobalto al pie


# Paleta del manual de marca Tonko (2026-11-10). Contraste WCAG sobre blanco:
# tinta 17:1, cobalto 5.6:1 (y blanco sobre cobalto), gris 6.9:1.
INK = colors.HexColor("#17172B")
COBALT = colors.HexColor("#2B4EFF")
CORAL = colors.HexColor("#FF6F61")
ROW_LINE = colors.HexColor("#E4E1EA")
ROW_TINT = colors.HexColor("#F1F3FF")  # renglones alternos, tinte cobalto muy claro
MUTED = colors.HexColor("#5A5A6E")
RULE = colors.HexColor("#C9C6D3")  # divisiones finas, decorativo


def _business_whatsapp() -> str:
    """WhatsApp del negocio (Configuración), 10 dígitos o vacío."""
    config = BusinessConfig.objects.filter(is_active=True).only("whatsapp_number").first()
    return config.whatsapp_number if config else ""


def _whatsapp_qr(digits: str, size: float) -> Drawing:
    """QR que abre el chat de WhatsApp del negocio (lada de México 52)."""
    widget = QrCodeWidget(f"https://wa.me/52{digits}", barFillColor=INK, barBorder=0)
    x1, y1, x2, y2 = widget.getBounds()
    drawing = Drawing(size, size, transform=[size / (x2 - x1), 0, 0, size / (y2 - y1), 0, 0])
    drawing.add(widget)
    return drawing


class QuotePDFService:
    """
    Genera el PDF de una cotización (pedido, cotización rápida o estimado público).
    """

    VALIDITY_DAYS = 7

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

    # --- Piezas compartidas ---

    @staticmethod
    def _money(value) -> str:
        return f"${value:,.2f}"

    @staticmethod
    def _delivery_text(low: int, high: int) -> str:
        return f"{low} a {high} días hábiles tras el anticipo"

    @staticmethod
    def _date(value: datetime) -> str:
        return timezone.localtime(value).strftime("%d/%m/%Y")

    @classmethod
    def _new_doc(cls, buffer: BytesIO) -> SimpleDocTemplate:
        return SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=_MARGIN,
            rightMargin=_MARGIN,
            topMargin=1.4 * cm,
            bottomMargin=_FOOTER_H + 0.5 * cm,
        )

    @staticmethod
    def _styles() -> dict[str, ParagraphStyle]:
        base = getSampleStyleSheet()["Normal"]

        def make(name: str, **kwargs) -> ParagraphStyle:
            return ParagraphStyle(name, parent=base, textColor=kwargs.pop("textColor", INK), **kwargs)

        return {
            "brand": make("brand", fontName="Helvetica-Bold", fontSize=19, leading=23),
            "tagline": make("tagline", fontSize=8, leading=10, textColor=MUTED, leftIndent=46),
            "contact": make("contact", fontSize=8, leading=13, textColor=MUTED),
            "doc_title": make(
                "doc_title", fontName="Helvetica-Bold", fontSize=30, leading=34, alignment=2, textColor=COBALT
            ),
            "meta": make("meta", fontSize=8, leading=11, textColor=MUTED, alignment=2),
            "label": make("label", fontName="Helvetica-Bold", fontSize=7, leading=9, textColor=MUTED),
            "name": make("name", fontName="Helvetica-Bold", fontSize=12, leading=15),
            "value": make("value", fontName="Helvetica-Bold", fontSize=9.5, leading=12),
            "big": make("big", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=colors.white),
            "on_color": make("on_color", fontName="Helvetica-Bold", fontSize=7, leading=9, textColor=colors.white),
            "foot_title": make("foot_title", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=COBALT, spaceAfter=3),
            "muted": make("muted", fontSize=8.5, leading=11, textColor=MUTED),
            "cell_bold": make("cell_bold", fontName="Helvetica-Bold", fontSize=9.5, leading=12),
            "section": make(
                "section", fontName="Helvetica-Bold", fontSize=8, leading=10, spaceBefore=2, spaceAfter=5, textColor=COBALT
            ),
            "note": make("note", fontSize=7.8, leading=10, textColor=MUTED, spaceAfter=1.5),
        }

    @classmethod
    def _header(cls, st: dict, doc_title: str, meta_lines: list[str]) -> list:
        """Logo, barra coral y contacto a la izquierda; título grande en cobalto a la derecha."""
        brand = [Paragraph(_LOGO_TAG + "Tonko", st["brand"]), Paragraph("Detalles que se cuidan.", st["tagline"])]
        square = '<font color="#FF6F61">&#9632;</font>&nbsp;&nbsp;'
        whatsapp = _business_whatsapp()
        contact = [Paragraph(square + "Tuxtla Gutiérrez, Chiapas", st["contact"])]
        if whatsapp:
            contact.append(Paragraph(square + f"WhatsApp {format_mx_phone(whatsapp)}", st["contact"]))
        right = [Paragraph(escape(doc_title.upper()), st["doc_title"]), Spacer(1, 2)]
        right += [Paragraph(escape(line), st["meta"]) for line in meta_lines]

        w = _CONTENT_WIDTH
        table = Table([[brand, "", contact, right]], colWidths=[w * 0.29, 0.14 * cm, w * 0.29, None])
        table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BACKGROUND", (1, 0), (1, 0), CORAL),  # barra vertical de acento
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("LEFTPADDING", (2, 0), (2, 0), 10),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        return [table, Spacer(1, 0.7 * cm)]

    @classmethod
    def _info_row(
        cls,
        st: dict,
        to_label: str,
        to_lines: list[str],
        dates: list[tuple[str, str]],
        total_label: str,
        total_value: str,
    ) -> list:
        """Para (nombre en mayúsculas) · fechas subrayadas · bloque cobalto con el total a pagar."""
        to_cell: list = [Paragraph(escape(to_label.upper()), st["label"]), Spacer(1, 3)]
        for i, line in enumerate(to_lines):
            to_cell.append(Paragraph(escape(line.upper() if i == 0 else line), st["name" if i == 0 else "muted"]))

        date_rows = []
        for label, value in dates:
            date_rows.append([Paragraph(escape(label.upper()), st["label"])])
            date_rows.append([Paragraph(escape(value), st["value"])])
        date_table = Table(date_rows, colWidths=[4.0 * cm], hAlign="LEFT")
        date_table.setStyle(
            TableStyle(
                [
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 1),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                    *[("LINEBELOW", (0, i), (-1, i), 0.5, RULE) for i in range(1, len(date_rows), 2)],
                    *[("BOTTOMPADDING", (0, i), (-1, i), 6) for i in range(1, len(date_rows), 2)],
                ]
            )
        )

        total_box = Table(
            [[Paragraph(escape(total_label.upper()), st["on_color"])], [Paragraph(escape(total_value), st["big"])]],
            colWidths=[_CONTENT_WIDTH * 0.30],
        )
        total_box.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), COBALT),
                    ("LEFTPADDING", (0, 0), (-1, -1), 12),
                    ("TOPPADDING", (0, 0), (-1, 0), 10),
                    ("BOTTOMPADDING", (0, -1), (-1, -1), 12),
                ]
            )
        )

        w = _CONTENT_WIDTH
        table = Table([[to_cell, date_table, total_box]], colWidths=[w * 0.40, w * 0.30, w * 0.30])
        table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        return [table, Spacer(1, 0.45 * cm)]

    @staticmethod
    def _line_table_style(rows: int, pad: float = 6) -> list:
        """Encabezado cobalto con texto blanco; renglones separados por líneas finas."""
        return [
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 7.5),
            ("TEXTCOLOR", (0, 0), (-1, -1), INK),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("BACKGROUND", (0, 0), (-1, 0), COBALT),
            *[("BACKGROUND", (0, i), (-1, i), ROW_TINT) for i in range(2, rows, 2)],
            *[("LINEBELOW", (0, i), (-1, i), 0.6, ROW_LINE) for i in range(1, rows - 1)],
            ("LINEBELOW", (0, rows - 1), (-1, rows - 1), 0.8, INK),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("ALIGN", (-1, 0), (-1, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), pad),
            ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
            ("TOPPADDING", (0, 0), (-1, 0), 7),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ]

    @classmethod
    def _items_table(cls, st: dict, items: list[tuple[str, str, str, str, str]]) -> Table:
        """items: (concepto, detalle, cantidad, precio, total)."""
        data = [["CONCEPTO", "PRECIO", "CANT.", "TOTAL"]]
        for concept, detail, qty, price, total in items:
            cell: list = [Paragraph(escape(concept), st["cell_bold"])]
            if detail:
                cell.append(Paragraph(escape(detail), st["muted"]))
            data.append([cell, price, qty, total])

        w = _CONTENT_WIDTH
        table = Table(data, colWidths=[w * 0.46, w * 0.19, w * 0.14, w * 0.21])
        table.setStyle(TableStyle(cls._line_table_style(len(data), pad=9)))
        return table

    @classmethod
    def _piece_rows(
        cls, items: list[dict], price: Decimal, concept: str, detail: str, show_grams: bool
    ) -> list[tuple[str, str, str, str, str]]:
        """
        Renglones del PDF. Sin piezas capturadas: un solo concepto con el precio
        completo. Con piezas: el precio se reparte por gramos × cantidad (o solo por
        cantidad si falta algún peso); es solo presentación, el total no cambia.
        """
        if not items:
            return [(concept, detail, "1", cls._money(price), cls._money(price))]

        def grams(item: dict) -> Decimal:
            return Decimal(str(item["grams"])) if item.get("grams") not in (None, "") else Decimal("0")

        by_weight = all(grams(item) > 0 for item in items)
        weights = [(grams(item) if by_weight else Decimal("1")) * item["quantity"] for item in items]
        total_weight = sum(weights)
        units = [
            (price * w / total_weight / item["quantity"]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            for item, w in zip(items, weights)
        ]
        lines = [unit * item["quantity"] for unit, item in zip(units, items)]
        # Los centavos que sobran o faltan por redondeo van a una pieza de cantidad 1
        # (así su precio unitario sigue cuadrando); si no hay, a la primera.
        diff = price - sum(lines)
        target = next((i for i, item in enumerate(items) if item["quantity"] == 1), 0)
        lines[target] += diff
        units[target] = (lines[target] / items[target]["quantity"]).quantize(Decimal("0.01"))

        return [
            (
                item["name"],
                f"{grams(item):,.2f} g c/u" if show_grams and grams(item) > 0 else "",
                str(item["quantity"]),
                cls._money(unit),
                cls._money(line),
            )
            for item, unit, line in zip(items, units, lines)
        ]

    @classmethod
    def _amounts_table(cls, st: dict, title: str, rows: list[tuple[str, str]]) -> list:
        """Tabla de dos columnas (concepto / monto), mismo estilo."""
        rows = [(label, amount) for label, amount in rows if amount != "$0.00"] or rows  # sin renglones en cero
        data = [["CONCEPTO", "MONTO"], *[[escape(label), amount] for label, amount in rows]]
        table = Table(data, colWidths=[_CONTENT_WIDTH * 0.7, _CONTENT_WIDTH * 0.3])
        table.setStyle(TableStyle(cls._line_table_style(len(data), pad=1.8)))
        return [Paragraph(escape(title.upper()), st["section"]), table]

    @classmethod
    def _totals_block(cls, rows: list[tuple[str, str]], total_label: str, total_value: str) -> Table:
        """Totales a la derecha; el total final en un bloque cobalto."""
        data = [*[[escape(label), value] for label, value in rows], [escape(total_label.upper()), total_value]]
        last = len(data) - 1
        table = Table(data, colWidths=[4.8 * cm, 3.4 * cm], hAlign="RIGHT")
        table.setStyle(
            TableStyle(
                [
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("TEXTCOLOR", (0, 0), (-1, -1), INK),
                    *([("TEXTCOLOR", (0, 0), (0, last - 1), MUTED)] if last else []),
                    ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                    ("BACKGROUND", (0, last), (-1, last), COBALT),
                    ("TEXTCOLOR", (0, last), (-1, last), colors.white),
                    ("FONTNAME", (0, last), (-1, last), "Helvetica-Bold"),
                    ("FONTSIZE", (0, last), (-1, last), 11.5),
                    ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
                    ("TOPPADDING", (0, last), (-1, last), 9),
                    ("BOTTOMPADDING", (0, last), (-1, last), 9),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ]
            )
        )
        return table

    @classmethod
    def _payment_options(cls, st: dict, total: Decimal, discount_pct: Decimal) -> list:
        deposit = (total / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        full_with_discount = (total * (1 - discount_pct)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        discount_label = f"{(discount_pct * 100):.0f}%"

        data = [
            ["OPCIÓN DE PAGO", "ANTICIPO", "AL ENTREGAR", "TOTAL"],
            ["50% anticipo + 50% al entregar", cls._money(deposit), cls._money(deposit), cls._money(total)],
            [
                f"100% anticipado ({discount_label} de descuento)",
                cls._money(full_with_discount),
                "—",
                cls._money(full_with_discount),
            ],
        ]
        w = _CONTENT_WIDTH
        table = Table(data, colWidths=[w * 0.40, w * 0.20, w * 0.20, w * 0.20])
        table.setStyle(TableStyle(cls._line_table_style(len(data), pad=4)))
        return [KeepTogether([table])]

    @classmethod
    def _notes(cls, st: dict, lines: list[str]) -> list:
        """Términos a la izquierda (dos tercios); dudas y pago a la derecha, separados por una línea."""
        bullet = '<font color="#FF6F61">&#8226;</font> '
        terms = [Paragraph("TÉRMINOS Y CONDICIONES", st["foot_title"])]
        terms += [Paragraph(bullet + escape(line), st["note"]) for line in lines]
        whatsapp = _business_whatsapp()
        contact: list = []
        if whatsapp:
            contact += [
                Paragraph("¿DUDAS?", st["foot_title"]),
                Paragraph(f"WhatsApp {format_mx_phone(whatsapp)}", st["value"]),
                Paragraph("Escanea el código para escribirnos.", st["note"]),
            ]
        if whatsapp:
            side = Table([[_whatsapp_qr(whatsapp, 2.1 * cm), contact]], colWidths=[2.4 * cm, None])
        else:
            side = Table([[contact]])
        side.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        w = _CONTENT_WIDTH
        table = Table([[terms, side]], colWidths=[w * 0.56, w * 0.44])
        table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LINEABOVE", (0, 0), (-1, 0), 0.8, COBALT),
                    ("LINEBEFORE", (1, 0), (1, 0), 0.5, RULE),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("LEFTPADDING", (0, 0), (0, 0), 0),
                    ("LEFTPADDING", (1, 0), (1, 0), 12),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        return [KeepTogether([table])]

    @classmethod
    def _draw_page(cls, canvas, doc) -> None:
        """Fondo de cada hoja: ajolote tenue, corte coral arriba, franja de tinta y banda de contacto al pie."""
        canvas.saveState()
        # Marca de agua: va primero para quedar debajo de todo el contenido.
        mark_w = 8.5 * cm
        canvas.drawImage(
            str(_WATERMARK_PATH),
            _PAGE_W - mark_w + 1.2 * cm,
            _FOOTER_H,
            width=mark_w,
            height=mark_w * 509 / 952,
            mask="auto",
        )

        # Corte coral en la orilla derecha, arriba.
        edge = 0.55 * cm
        canvas.setFillColor(CORAL)
        path = canvas.beginPath()
        path.moveTo(_PAGE_W, _PAGE_H)
        path.lineTo(_PAGE_W - edge, _PAGE_H)
        path.lineTo(_PAGE_W - edge, _PAGE_H - 6 * cm)
        path.lineTo(_PAGE_W, _PAGE_H - 7 * cm)
        path.close()
        canvas.drawPath(path, stroke=0, fill=1)
        canvas.setFillColor(INK)
        canvas.rect(0, _BAND_H, 0.18 * cm, _PAGE_H - _BAND_H, stroke=0, fill=1)

        # Banda cobalto con el contacto (blanco sobre cobalto 5.6:1).
        canvas.setFillColor(COBALT)
        canvas.rect(0, 0, _PAGE_W, _BAND_H, stroke=0, fill=1)
        canvas.setFillColor(CORAL)
        canvas.rect(0, 0, 3.2 * cm, _BAND_H, stroke=0, fill=1)
        baseline = _BAND_H / 2 - 3
        canvas.setFillColor(colors.white)
        whatsapp = getattr(doc, "business_whatsapp", "")
        if whatsapp:
            canvas.setFont("Helvetica-Bold", 8)
            canvas.drawString(3.2 * cm + 0.6 * cm, baseline, f"WhatsApp {format_mx_phone(whatsapp)}")
        canvas.setFont("Helvetica", 8)
        canvas.drawCentredString(_PAGE_W / 2 + 1.6 * cm, baseline, "Tuxtla Gutiérrez, Chiapas")
        canvas.drawRightString(_PAGE_W - _MARGIN - 6, baseline, f"Página {doc.page}")

        # El espaciado de letras se queda en el canvas: por eso va al último.
        text = canvas.beginText(_MARGIN + 6, _BAND_H + 0.45 * cm)
        text.setFont("Helvetica-Bold", 9)
        text.setCharSpace(1.6)
        text.setFillColor(COBALT)
        text.textOut("GRACIAS POR TU PREFERENCIA")
        canvas.drawText(text)
        canvas.restoreState()

    @classmethod
    def _build(cls, doc: SimpleDocTemplate, elements: list, buffer: BytesIO) -> bytes:
        doc.business_whatsapp = _business_whatsapp()  # lo lee _draw_page en cada hoja
        doc.build(elements, onFirstPage=cls._draw_page, onLaterPages=cls._draw_page)
        return buffer.getvalue()

    @staticmethod
    def _bank_details(st: dict, reference: str) -> list:
        """
        Recuadro "Datos para transferir" (Configuración → Instrucciones de pago). Solo en
        las cotizaciones que el negocio le manda a su cliente, nunca en el estimado
        público que cualquiera puede descargar.
        """
        bank = PaymentInstructions.objects.filter(is_active=True).first()
        if bank is None:
            return []

        def cell(pairs: list[tuple[str, str]]) -> list:
            return [Paragraph(f"<b>{label}:</b> {escape(value)}", st["note"]) for label, value in pairs if value]

        left = cell([("Banco", bank.bank_name), ("Titular", bank.account_holder), ("Concepto", reference)])
        right = cell([("CLABE", bank.clabe), ("Cuenta", bank.account_number), ("Tarjeta", bank.card_number)])
        if bank.additional_notes:
            right.append(Paragraph(escape(bank.additional_notes), st["note"]))

        w = _CONTENT_WIDTH
        title = Paragraph('DATOS PARA TRANSFERIR <font color="#5A5A6E">· también aceptamos efectivo</font>', st["foot_title"])
        table = Table([[title, ""], [left, right]], colWidths=[w * 0.5, w * 0.5])
        table.setStyle(
            TableStyle(
                [
                    ("SPAN", (0, 0), (-1, 0)),
                    ("BACKGROUND", (0, 0), (-1, -1), ROW_TINT),
                    ("LINEBEFORE", (0, 0), (0, -1), 2.5, COBALT),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 12),
                    ("TOPPADDING", (0, 0), (-1, 0), 7),
                    ("TOPPADDING", (0, 1), (-1, 1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 0),
                    ("BOTTOMPADDING", (0, 1), (-1, 1), 7),
                ]
            )
        )
        return [Spacer(1, 0.25 * cm), KeepTogether([table])]

    @classmethod
    def _standard_notes(cls) -> list[str]:
        return [
            "El anticipo debe realizarse en un plazo máximo de 72 horas para iniciar producción.",
            f"Esta cotización tiene una vigencia de {cls.VALIDITY_DAYS} días a partir de su emisión.",
            "Precios, tiempos de producción y demás condiciones sujetos a nuestras políticas y restricciones vigentes.",
        ]

    # --- Cotización de un pedido ---

    @classmethod
    def generate(cls, quote: Quote, viewer_is_admin: bool = False) -> bytes:
        buffer = BytesIO()
        doc = cls._new_doc(buffer)
        st = cls._styles()

        order = quote.order
        customer = order.customer
        customer_name = f"{customer.first_name} {customer.last_name}".strip()
        valid_until = quote.expires_at or quote.created_at + timedelta(days=cls.VALIDITY_DAYS)
        status = cls.QUOTE_STATUS_LABELS.get(quote.quote_status, quote.quote_status)

        elements = cls._header(st, "Cotización", [f"No. {str(quote.id)[:8].upper()}", f"Estado: {status}"])
        elements += cls._info_row(
            st,
            "Para",
            [customer_name or "Cliente", format_mx_phone(customer.phone)],
            [
                ("Emitida", cls._date(quote.created_at)),
                ("Válida hasta", cls._date(valid_until)),
                ("Entrega estimada", cls._delivery_text(
                    *delivery_business_days(
                        order.priority,
                        quote.finish_level,
                        quote.print_time_hours,
                        snapshot.failure_percentage if (snapshot := getattr(quote, "snapshot", None)) else Decimal("0"),
                    )
                )),
            ],
            "Total a pagar",
            cls._money(quote.total_price),
        )

        delivery = cls.DELIVERY_METHOD_LABELS.get(order.delivery_method, order.delivery_method)
        if viewer_is_admin:
            # Copia interna: ficha técnica que alimentó el cálculo (tipo, prioridad,
            # peso, tiempo, entrega) como renglón de detalle del concepto.
            detail = " · ".join(
                [
                    cls.REQUEST_TYPE_LABELS.get(order.request_type, order.request_type),
                    cls.PRIORITY_LABELS.get(order.priority, order.priority),
                    f"{quote.weight_grams:,.2f} g",
                    f"{quote.print_time_hours:,.2f} h",
                    delivery,
                ]
            )
        else:
            # Copia cliente: sin tipo, prioridad, peso ni tiempo de impresión (datos
            # internos). La entrega solo se muestra si hay envío de por medio.
            detail = delivery if order.delivery_method == "SHIPPING" else ""

        # Precio antes del descuento, para que "concepto − descuento = total" cuadre a la vista.
        price = quote.total_price + quote.discount_amount
        elements.append(cls._items_table(st, cls._piece_rows(quote.items, price, order.title, detail, viewer_is_admin)))
        elements.append(Spacer(1, 0.3 * cm))

        totals: list[tuple[str, str]] = []
        if viewer_is_admin:
            # Copia interna: desglose completo de costeo, incluida la ganancia.
            elements += cls._amounts_table(
                st,
                "Desglose de costos (uso interno)",
                [
                    ("Material", cls._money(quote.material_cost)),
                    ("Energía", cls._money(quote.energy_cost)),
                    ("Mano de obra", cls._money(quote.labor_cost)),
                    ("Postprocesado", cls._money(quote.post_processing_cost)),
                    ("Empaque", cls._money(quote.packaging_cost)),
                    ("Riesgo / fallos", cls._money(quote.risk_cost)),
                    ("Depreciación", cls._money(quote.depreciation_cost)),
                    ("Envío", cls._money(quote.shipping_cost)),
                ],
            )
            elements.append(Spacer(1, 0.3 * cm))
            totals += [("Subtotal", cls._money(quote.subtotal)), ("Ganancia", cls._money(quote.profit_amount))]

        if quote.discount_amount > 0:
            totals.append(("Descuento (pago total)", f"-{cls._money(quote.discount_amount)}"))
        if viewer_is_admin:
            if quote.tax_amount > 0:
                totals.append(("IVA", cls._money(quote.tax_amount)))
            # El ajuste de redondeo es interno — nunca se le muestra al cliente.
            if quote.rounding_adjustment > 0:
                totals.append(("Ajuste de precio", cls._money(quote.rounding_adjustment)))
        elements.append(cls._totals_block(totals, "Total (MXN)", cls._money(quote.total_price)))
        elements.append(Spacer(1, 0.35 * cm))

        try:
            discount_pct = quote.snapshot.full_payment_discount_percentage / 100
        except ObjectDoesNotExist:
            discount_pct = Decimal("0.05")
        elements += cls._payment_options(st, quote.total_price, discount_pct)
        if not viewer_is_admin:  # la copia interna no necesita tus propios datos bancarios
            elements += cls._bank_details(st, f"Cotización {str(quote.id)[:8].upper()}")
        elements.append(Spacer(1, 0.3 * cm))
        elements += cls._notes(st, cls._standard_notes())

        return cls._build(doc, elements, buffer)

    # --- Cotización rápida ---

    @classmethod
    def generate_quick_quote(
        cls,
        customer_name: str,
        customer_phone: str,
        result: dict,
        priority: str,
        viewer_is_admin: bool,
        items: list[dict] | None = None,
    ) -> bytes:
        """
        PDF de una cotización rápida armada por el admin para alguien que
        pregunta precio (WhatsApp, en persona) sin cuenta ni pedido
        registrado — no hay `Quote`/`order` de por medio, `result` es la
        salida de QuoteCalculatorService.calculate() (misma fórmula oficial,
        nada se persiste en BD). Mismo criterio admin/cliente que generate():
        la copia cliente nunca ve el desglose de costos.
        """
        buffer = BytesIO()
        doc = cls._new_doc(buffer)
        st = cls._styles()

        now = timezone.now()
        elements = cls._header(st, "Cotización", ["Cotización rápida"])
        elements += cls._info_row(
            st,
            "Para",
            [customer_name, format_mx_phone(customer_phone)],
            [
                ("Emitida", cls._date(now)),
                ("Válida hasta", cls._date(now + timedelta(days=cls.VALIDITY_DAYS))),
                ("Entrega estimada", cls._delivery_text(result["delivery_days_min"], result["delivery_days_max"])),
            ],
            "Total a pagar",
            cls._money(result["total_price"]),
        )

        detail = ""
        if viewer_is_admin:
            parts = [f"Prioridad: {cls.PRIORITY_LABELS.get(priority, priority)}"]
            if result.get("weight_grams") is not None:
                parts.append(f"{Decimal(str(result['weight_grams'])):,.2f} g")
            detail = " · ".join(parts)

        price = result["total_price"] + result["discount_amount"]
        elements.append(
            cls._items_table(
                st, cls._piece_rows(items or [], price, "Pieza impresa en 3D", detail, viewer_is_admin)
            )
        )
        elements.append(Spacer(1, 0.3 * cm))

        totals: list[tuple[str, str]] = []
        if viewer_is_admin:
            elements += cls._amounts_table(
                st,
                "Desglose de costos (uso interno)",
                [
                    ("Material", cls._money(result["material_cost"])),
                    ("Energía", cls._money(result["energy_cost"])),
                    ("Mano de obra", cls._money(result["labor_cost"])),
                    ("Postprocesado", cls._money(result["post_processing_cost"])),
                    ("Empaque", cls._money(result["packaging_cost"])),
                    ("Riesgo / fallos", cls._money(result["risk_cost"])),
                    ("Depreciación", cls._money(result["depreciation_cost"])),
                    ("Envío", cls._money(result["shipping_cost"])),
                ],
            )
            elements.append(Spacer(1, 0.3 * cm))
            totals += [("Subtotal", cls._money(result["subtotal"])), ("Ganancia", cls._money(result["profit_amount"]))]

        if result["discount_amount"] > 0:
            totals.append(("Descuento (pago total)", f"-{cls._money(result['discount_amount'])}"))
        if viewer_is_admin and result["tax_amount"] > 0:
            totals.append(("IVA", cls._money(result["tax_amount"])))
        # El ajuste de redondeo es interno — solo la copia admin lo ve.
        if viewer_is_admin and result["rounding_adjustment"] > 0:
            totals.append(("Ajuste de precio", cls._money(result["rounding_adjustment"])))
        elements.append(cls._totals_block(totals, "Total (MXN)", cls._money(result["total_price"])))
        elements.append(Spacer(1, 0.35 * cm))

        discount_pct = result["config"].full_payment_discount_percentage / Decimal("100")
        elements += cls._payment_options(st, result["total_price"], discount_pct)
        if not viewer_is_admin:  # la copia interna no necesita tus propios datos bancarios
            elements += cls._bank_details(st, customer_name)
        elements.append(Spacer(1, 0.3 * cm))
        elements += cls._notes(
            st,
            [
                "Esta es una cotización preliminar capturada a mano por el negocio, no corresponde a un pedido "
                "registrado en el sistema — el precio final se confirma al crear el pedido.",
                *cls._standard_notes(),
            ],
        )

        return cls._build(doc, elements, buffer)

    # --- Estimado de la calculadora pública ---

    @classmethod
    def generate_public_estimate(cls, data: dict) -> bytes:
        """
        PDF de la calculadora pública (cotizador exprés): nada de esto viene
        de un Quote real en BD — son los mismos números que el visitante ya
        ve en pantalla, capturados a mano. No hay `Quote`/`order` de por
        medio, así que no reutiliza `generate()`.

        El nombre del proyecto y los nombres de "otros costos" los escribe un
        visitante anónimo — todo texto libre pasa por `escape()` (los helpers
        ya lo hacen), o un "<"/"&" suelto rompería la generación del PDF.
        """
        buffer = BytesIO()
        doc = cls._new_doc(buffer)
        st = cls._styles()

        project_label = data["project_name"] or "Cotización exprés"
        quantity = data["quantity"]
        if quantity > 1:
            total_label, total_value = f"Total ({quantity} piezas)", cls._money(data["client_total_batch"])
        else:
            total_label, total_value = "Total por pieza", cls._money(data["client_total_per_piece"])

        elements = cls._header(st, "Estimado", ["Calculadora de costos"])
        elements += cls._info_row(
            st,
            "Proyecto",
            [project_label, f"Cantidad: {quantity} pieza(s)"],
            [("Emitido", cls._date(timezone.now()))],
            total_label,
            total_value,
        )

        # Desglose de costos que el visitante ya vio en pantalla.
        rows = [(line["label"], cls._money(line["amount"])) for line in data["lines"]]
        elements += cls._amounts_table(st, "Desglose de costos", rows)
        elements.append(Spacer(1, 0.3 * cm))

        totals = [
            ("Subtotal", cls._money(data["subtotal"])),
            (f"Margen de ganancia ({data['margin_percentage']:,.0f}%)", cls._money(data["margin_amount"])),
        ]
        if data["tax_amount"] > 0:
            totals.append((f"Impuestos ({data['tax_percentage']:,.0f}%)", cls._money(data["tax_amount"])))
        if quantity > 1:
            totals.append(("Total por pieza", cls._money(data["client_total_per_piece"])))
        elements.append(cls._totals_block(totals, total_label, total_value))
        elements.append(Spacer(1, 0.35 * cm))

        notes = [
            "Este es un estimado que tú mismo capturaste en la calculadora — no es una cotización oficial "
            "de un pedido en Tonko.",
            "Precios y tiempos sujetos a nuestras políticas y restricciones vigentes.",
        ]
        if data["shipping_note"]:
            notes.insert(0, f"Envío: {data['shipping_note']}")
        elements += cls._notes(st, notes)

        return cls._build(doc, elements, buffer)
