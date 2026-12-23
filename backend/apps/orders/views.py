"""
Vistas para la app orders.
"""

import uuid

from django.conf import settings as django_settings
from django.core.files.storage import default_storage
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.permissions import IsAdmin, is_owner_or_admin
from core.responses import created_response, error_response, success_response
from core.uploads import validate_upload

from . import selectors, services
from .serializers import (
    AdminOrderCreateSerializer,
    AdminOrderDetailSerializer,
    AdminOrderListSerializer,
    BulkDeleteOrdersSerializer,
    CreateInternalNoteSerializer,
    InternalNoteSerializer,
    RequestFileSerializer,
    RequestFileUploadSerializer,
)

# --- Vistas para clientes ---












class OrderFileListUploadView(APIView):
    """Lista archivos de un pedido o sube un nuevo archivo."""

    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        order = selectors.get_order_by_id(str(order_id))
        if not order:
            return error_response("Order not found", status_code=status.HTTP_404_NOT_FOUND)
        if not is_owner_or_admin(request, order):
            return error_response("Permission denied", status_code=status.HTTP_403_FORBIDDEN)

        files = selectors.get_files_for_order(str(order_id))
        serializer = RequestFileSerializer(files, many=True, context={"request": request})
        return success_response(
            data={"results": serializer.data},
            message="Files retrieved",
        )

    def post(self, request, order_id):
        order = selectors.get_order_by_id(str(order_id))
        if not order:
            return error_response("Order not found", status_code=status.HTTP_404_NOT_FOUND)
        if not is_owner_or_admin(request, order):
            return error_response("Permission denied", status_code=status.HTTP_403_FORBIDDEN)

        uploaded_file = request.FILES.get("file")

        if uploaded_file:
            # Solo imágenes de referencia — decisión explícita del usuario
            # (2026-10-16): uso personal, el archivo 3D (STL/OBJ/3MF) ya no
            # se guarda en el servidor, el cliente lo manda por WhatsApp.
            allowed_extensions = {".jpg", ".jpeg", ".png", ".webp"}
            error = validate_upload(uploaded_file, allowed_extensions, max_size_bytes=20 * 1024 * 1024)
            if error:
                return error_response(error, status_code=status.HTTP_400_BAD_REQUEST)

            file_type = request.data.get("file_type", "REFERENCE")
            ext = "." + uploaded_file.name.rsplit(".", 1)[-1].lower()
            safe_name = f"{uuid.uuid4().hex}{ext}"
            save_path = default_storage.save(f"orders/{order_id}/{safe_name}", uploaded_file)
            file_url = request.build_absolute_uri(django_settings.MEDIA_URL + save_path)

            req_file = services.OrderService.upload_file(
                order=order,
                file_url=file_url,
                file_type=file_type,
                original_filename=uploaded_file.name,
                mime_type=uploaded_file.content_type or "application/octet-stream",
                file_size_bytes=uploaded_file.size,
                user=request.user,
            )

            return created_response(
                data={"id": str(req_file.id), "file_type": req_file.file_type},
                message="File uploaded",
            )

        serializer = RequestFileUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        req_file = services.OrderService.upload_file(
            order=order,
            file_url=serializer.validated_data["file_url"],
            file_type=serializer.validated_data["file_type"],
            original_filename=serializer.validated_data["original_filename"],
            mime_type=serializer.validated_data["mime_type"],
            file_size_bytes=serializer.validated_data["file_size_bytes"],
            user=request.user,
        )
        return created_response(
            data={"id": str(req_file.id), "file_type": req_file.file_type},
            message="File uploaded",
        )


# --- Vistas administrativas ---


class AdminOrderListView(APIView):
    """Lista todos los pedidos con filtros. Solo administradores."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from django.core.paginator import Paginator

        try:
            page_size = max(1, min(int(request.query_params.get("page_size", 20)), 100))
        except (ValueError, TypeError):
            return error_response(
                "page_size debe ser un entero positivo.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        orders = selectors.get_all_orders(
            status=request.query_params.get("status"),
            priority=request.query_params.get("priority"),
            customer_id=request.query_params.get("customer_id"),
            request_type=request.query_params.get("request_type"),
            delivery_method=request.query_params.get("delivery_method"),
            created_from=request.query_params.get("created_from"),
            created_to=request.query_params.get("created_to"),
        )
        paginator = Paginator(orders, page_size)
        page = paginator.get_page(request.query_params.get("page", 1))
        serializer = AdminOrderListSerializer(page.object_list, many=True)
        return success_response(
            data={
                "count": paginator.count,
                "num_pages": paginator.num_pages,
                "results": serializer.data,
            },
            message="Orders retrieved",
        )


class AdminOrderCreateView(APIView):
    """Crea un pedido a nombre de un cliente. Solo administradores."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        serializer = AdminOrderCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        from apps.authentication.models import User

        if serializer.validated_data.get("customer_id"):
            try:
                customer = User.objects.get(id=serializer.validated_data["customer_id"])
            except User.DoesNotExist:
                return error_response("Cliente no encontrado.", status_code=status.HTTP_404_NOT_FOUND)
        else:
            # Cliente nuevo (aún sin cuenta) — RegisterService reutiliza la
            # cuenta existente si ese teléfono ya estaba registrado, en vez
            # de duplicarla.
            from apps.authentication.services import RegisterService

            customer = RegisterService().register(
                {
                    "phone": serializer.validated_data["customer_phone"],
                    "first_name": serializer.validated_data["customer_first_name"],
                    "last_name": serializer.validated_data.get("customer_last_name", ""),
                }
            )

        order = services.OrderService.create_order(
            customer=customer,
            data=serializer.validated_data,
        )
        return created_response(
            data={"id": str(order.id), "status": order.status},
            message="Order created by admin",
        )


class AdminOrderDetailView(APIView):
    """Detalle completo de cualquier pedido. Solo administradores."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, order_id):
        order = selectors.get_order_by_id(str(order_id))
        if not order:
            return error_response("Order not found", status_code=status.HTTP_404_NOT_FOUND)

        serializer = AdminOrderDetailSerializer(order)
        return success_response(data=serializer.data, message="Order retrieved")

    def delete(self, request, order_id):
        order = selectors.get_order_by_id(str(order_id))
        if not order:
            return error_response("Order not found", status_code=status.HTTP_404_NOT_FOUND)

        try:
            services.OrderService.delete_order(order)
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return success_response(data={}, message="Order deleted")


class AdminBulkDeleteOrdersView(APIView):
    """
    Elimina lógicamente varios pedidos a la vez (selección múltiple en el
    panel admin). Solo administradores.
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        serializer = BulkDeleteOrdersSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)

        result = services.OrderService.delete_orders(
            [str(order_id) for order_id in serializer.validated_data["order_ids"]]
        )
        return success_response(data=result, message="Bulk delete processed")


class AdminInternalNotesView(APIView):
    """Lista y crea notas internas de un pedido. Solo administradores."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, order_id):
        order = selectors.get_order_by_id(str(order_id))
        if not order:
            return error_response("Order not found", status_code=status.HTTP_404_NOT_FOUND)
        notes = selectors.get_internal_notes_for_order(str(order_id))
        serializer = InternalNoteSerializer(notes, many=True)
        return success_response(
            data={"count": notes.count(), "results": serializer.data},
            message="Internal notes retrieved",
        )

    def post(self, request, order_id):
        serializer = CreateInternalNoteSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response("Validation error", errors=serializer.errors)
        order = selectors.get_order_by_id(str(order_id))
        if not order:
            return error_response("Order not found", status_code=status.HTTP_404_NOT_FOUND)
        note = services.InternalNoteService.create_note(
            order=order,
            user=request.user,
            content=serializer.validated_data["content"],
        )
        return created_response(
            data=InternalNoteSerializer(note).data,
            message="Internal note created",
        )


class AdminDashboardView(APIView):
    """Métricas del dashboard administrativo."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from decimal import Decimal

        from django.db.models import Count, F, Sum
        from django.db.models.functions import TruncMonth
        from django.utils import timezone

        from apps.orders.models import Order, OrderStatus
        from apps.payments.models import Payment, PaymentStatus

        now = timezone.now()
        first_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # Retroceder N meses sin dependencias externas
        def _months_back(dt, n: int):
            month = dt.month - n
            year = dt.year + (month - 1) // 12
            month = (month - 1) % 12 + 1
            return dt.replace(year=year, month=month, day=1)

        first_of_prev_month = _months_back(first_of_month, 1)
        six_months_ago = _months_back(first_of_month, 5)

        # --- Conteos existentes (backwards compatible) ---
        pending_orders = Order.objects.filter(status=OrderStatus.RECEIVED, is_deleted=False).count()
        quoted_orders = Order.objects.filter(status=OrderStatus.QUOTED, is_deleted=False).count()
        printing_orders = Order.objects.filter(status=OrderStatus.PRINTING, is_deleted=False).count()
        ready_orders = Order.objects.filter(status=OrderStatus.READY, is_deleted=False).count()
        pending_payments = Payment.objects.filter(payment_status=PaymentStatus.PENDING, is_deleted=False).count()

        # order__is_deleted=False, no solo is_deleted=False del propio pago:
        # eliminar un pedido (AdminOrderDetailView "Eliminar pedido") no
        # borra sus pagos — sin este filtro, un pedido de prueba eliminado
        # con un pago ya confirmado seguía sumando a los ingresos del mes.
        monthly_revenue = Payment.objects.filter(
            payment_status=PaymentStatus.CONFIRMED,
            created_at__gte=first_of_month,
            is_deleted=False,
            order__is_deleted=False,
        ).exclude(payment_type="REFUND").aggregate(total=Sum("amount"))["total"] or Decimal("0")

        # --- Ingresos por mes (últimos 6 meses) ---
        revenue_by_month_qs = (
            Payment.objects.filter(
                payment_status=PaymentStatus.CONFIRMED,
                created_at__gte=six_months_ago,
                is_deleted=False,
                order__is_deleted=False,
            )
            .exclude(payment_type="REFUND")
            .annotate(month=TruncMonth("created_at"))
            .values("month")
            .annotate(revenue=Sum("amount"))
            .order_by("month")
        )
        # Ventas de piezas en existencia (catálogo): también son ingreso.
        from apps.catalog.models import StockSale

        sales_qs = (
            StockSale.objects.filter(sold_at__gte=six_months_ago)
            .annotate(month=TruncMonth("sold_at"))
            .values("month")
            .annotate(revenue=Sum(F("unit_price") * F("quantity")))
        )
        revenue_months: dict = {r["month"]: r["revenue"] for r in revenue_by_month_qs}
        for r in sales_qs:
            revenue_months[r["month"]] = revenue_months.get(r["month"], Decimal("0")) + r["revenue"]
        monthly_revenue += sum((r["revenue"] for r in sales_qs if r["month"] >= first_of_month), Decimal("0"))
        revenue_by_month = [
            {"month": month.strftime("%Y-%m"), "revenue": str(revenue_months[month])} for month in sorted(revenue_months)
        ]

        # --- Pedidos del mes actual vs anterior ---
        orders_this_month = Order.objects.filter(created_at__gte=first_of_month, is_deleted=False).count()
        orders_prev_month = Order.objects.filter(
            created_at__gte=first_of_prev_month,
            created_at__lt=first_of_month,
            is_deleted=False,
        ).count()

        # --- Tiempo promedio de entrega (días, pedidos entregados este mes) ---
        delivered_this_month = Order.objects.filter(
            status=OrderStatus.DELIVERED,
            delivered_at__gte=first_of_month,
            is_deleted=False,
        )
        delivery_times: list[float] = []
        for order in delivered_this_month:
            delivery_times.append((order.delivered_at - order.created_at).total_seconds() / 86400)
        avg_delivery_days = round(sum(delivery_times) / len(delivery_times), 1) if delivery_times else None

        # --- Tasa de cancelación del mes ---
        cancelled_this_month = Order.objects.filter(
            status=OrderStatus.CANCELLED,
            cancelled_at__gte=first_of_month,
            is_deleted=False,
        ).count()
        cancellation_rate = round(cancelled_this_month / orders_this_month * 100, 1) if orders_this_month > 0 else 0

        # --- Top tipos de solicitud del mes ---
        request_type_counts = list(
            Order.objects.filter(created_at__gte=first_of_month, is_deleted=False)
            .values("request_type")
            .annotate(count=Count("id"))
            .order_by("-count")[:3]
        )

        # --- Pedidos por prioridad del mes ---
        priority_counts = list(
            Order.objects.filter(created_at__gte=first_of_month, is_deleted=False)
            .values("priority")
            .annotate(count=Count("id"))
            .order_by("-count")
        )

        # --- Materiales agotados ---
        # No hay relación entre Material y Order/Quote (el costeo usa
        # material_cost_per_kg de BusinessConfig, no el catálogo) — así que
        # no se puede saber qué pedidos en curso se ven afectados, solo
        # recordarle al admin qué material marcó como agotado.
        from apps.materials.models import Material

        materials_out_of_stock = list(
            Material.objects.filter(in_stock=False, is_active=True)
            .values("id", "name", "material_type")
            .order_by("name")
        )

        # --- Ganancia real (pedidos entregados, últimos 6 meses) ---
        from apps.orders.services import real_profit_by_month

        profit_by_month = real_profit_by_month(six_months_ago)
        current_month = first_of_month.strftime("%Y-%m")
        this_month_profit = next((p for p in profit_by_month if p["month"] == current_month), None)

        # --- Cotizaciones sin respuesta (pendientes con 2+ días; vencen a los 7) ---
        # ponytail: 2 días fijos, mover a BusinessConfig si se quiere editar
        from apps.quotes.models import Quote, QuoteStatus

        unanswered_quotes = [
            {
                "order_id": str(q.order_id),
                "order_title": q.order.title,
                "customer_first_name": q.order.customer.first_name,
                "customer_phone": q.order.customer.phone,
                "total_price": str(q.total_price),
                "created_at": q.created_at.isoformat(),
                "expires_at": q.expires_at.isoformat() if q.expires_at else None,
            }
            for q in Quote.objects.filter(
                quote_status=QuoteStatus.PENDING,
                order__is_deleted=False,
                created_at__lte=now - timezone.timedelta(days=2),
            )
            .select_related("order__customer")
            .order_by("created_at")
        ]

        # --- Entregas en riesgo: fecha estimada vencida o a 2 días o menos, y aún sin terminar ---
        # FULLY_PAID es ambiguo (pago completo antes de imprimir o después de "Listo"): solo
        # cuenta si nunca pasó por READY.
        from apps.production.models import ProductionHistory

        today = timezone.localdate()
        late_orders = [
            {
                "order_id": str(o.id),
                "order_title": o.title,
                "customer_first_name": o.customer.first_name,
                "status": o.status,
                "estimated_delivery_date": o.estimated_delivery_date.isoformat(),
                "days_left": (o.estimated_delivery_date - today).days,
            }
            for o in Order.objects.filter(
                is_deleted=False,
                estimated_delivery_date__lte=today + timezone.timedelta(days=2),
                status__in=[
                    OrderStatus.DEPOSIT_PAID,
                    OrderStatus.PRINTING,
                    OrderStatus.POST_PROCESSING,
                    OrderStatus.FULLY_PAID,
                ],
            )
            .exclude(
                status=OrderStatus.FULLY_PAID,
                id__in=ProductionHistory.objects.filter(new_status=OrderStatus.READY).values("order_id"),
            )
            .select_related("customer")
            .order_by("estimated_delivery_date")
        ]

        # --- Saldos por cobrar: pedidos listos o entregados que aún deben parte del total ---
        from django.db.models import OuterRef, Q, Subquery, Value
        from django.db.models.functions import Coalesce

        accepted_total = Quote.objects.filter(
            order=OuterRef("pk"), quote_status=QuoteStatus.ACCEPTED, is_deleted=False
        ).values("total_price")[:1]
        balances = (
            Order.objects.filter(
                is_deleted=False,
                status__in=[OrderStatus.READY, OrderStatus.PENDING_BALANCE, OrderStatus.DELIVERED],
            )
            .annotate(
                total=Subquery(accepted_total),
                paid=Coalesce(
                    Sum("payments__amount", filter=Q(payments__payment_status=PaymentStatus.CONFIRMED, payments__is_deleted=False)),
                    Value(Decimal("0")),
                ),
            )
            .filter(total__gt=F("paid"))
            .select_related("customer")
            .order_by("updated_at")
        )
        balances_due = [
            {
                "order_id": str(o.id),
                "order_title": o.title,
                "customer_first_name": o.customer.first_name,
                "customer_phone": o.customer.phone,
                "status": o.status,
                "total": str(Decimal(o.total).quantize(Decimal("0.01"))),
                "balance": str((Decimal(o.total) - Decimal(o.paid)).quantize(Decimal("0.01"))),
            }
            for o in balances
        ]

        return success_response(
            data={
                "balances_due": balances_due,
                "late_orders": late_orders,
                "unanswered_quotes": unanswered_quotes,
                "monthly_profit": this_month_profit["profit"] if this_month_profit else "0.00",
                "monthly_profit_per_hour": this_month_profit["profit_per_hour"] if this_month_profit else None,
                "profit_by_month": profit_by_month,
                "pending_orders": pending_orders,
                "quoted_orders": quoted_orders,
                "printing_orders": printing_orders,
                "ready_orders": ready_orders,
                "pending_payments": pending_payments,
                "monthly_revenue": str(monthly_revenue),
                "revenue_by_month": revenue_by_month,
                "orders_this_month": orders_this_month,
                "orders_prev_month": orders_prev_month,
                "avg_delivery_days": avg_delivery_days,
                "cancellation_rate": cancellation_rate,
                "request_type_counts": request_type_counts,
                "priority_counts": priority_counts,
                "materials_out_of_stock": materials_out_of_stock,
            },
            message="Dashboard metrics retrieved",
        )


class AdminExportOrdersCSVView(APIView):
    """Exporta pedidos a CSV con filtros opcionales. Solo administradores."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        import csv

        from django.http import HttpResponse

        orders = selectors.get_all_orders(
            status=request.query_params.get("status"),
            created_from=request.query_params.get("created_from"),
            created_to=request.query_params.get("created_to"),
        )

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="pedidos.csv"'
        writer = csv.writer(response)
        writer.writerow(["id", "titulo", "telefono_cliente", "estado", "prioridad", "tipo", "pago", "creado"])
        for o in orders.select_related("customer"):
            writer.writerow([
                str(o.id),
                o.title,
                o.customer.phone,
                o.status,
                o.priority,
                o.request_type,
                o.payment_status,
                o.created_at.strftime("%Y-%m-%d %H:%M"),
            ])
        return response
