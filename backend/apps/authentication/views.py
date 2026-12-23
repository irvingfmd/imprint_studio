"""
Views de la app authentication.

Endpoints de login con contraseña, JWT y administración de usuarios.
Documentados en 04-api-specification.md
"""

import logging

from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.models import UserRole
from apps.authentication.selectors import get_all_users, get_user_by_id
from apps.authentication.serializers import (
    AdminCreateUserSerializer,
    AdminUserSerializer,
    BulkDeleteUsersSerializer,
    LoginSerializer,
    UpdateUserRoleSerializer,
    UserSerializer,
)
from apps.authentication.services import AdminUserService, JWTService
from core.permissions import IsAdmin
from core.responses import created_response, error_response, success_response
from core.throttles import LoginThrottle

logger = logging.getLogger(__name__)


class LoginView(APIView):
    """
    Login por teléfono + contraseña. Solo admin — ningún cliente tiene
    contraseña utilizable (RegisterService/AdminUserService los crean con
    set_unusable_password() salvo que se les asigne una a propósito), así
    que esto es en la práctica el único punto de entrada del sistema.
    POST /api/v1/auth/login/
    """

    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                message="Validation error",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(
            request,
            phone=serializer.validated_data["phone"],
            password=serializer.validated_data["password"],
        )
        # Mismo mensaje exista o no la cuenta, sea la contraseña incorrecta o
        # el usuario no sea admin — no da pistas de qué parte falló.
        if user is None or not user.is_admin:
            return error_response(
                "Teléfono o contraseña incorrectos.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        tokens = JWTService().generate_tokens(user)
        return success_response(data=tokens, message="Login successful")






class LogoutView(APIView):
    """
    Invalida el refresh token en el servidor.
    POST /api/v1/auth/logout/
    """

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        from rest_framework_simplejwt.exceptions import TokenError
        from rest_framework_simplejwt.tokens import RefreshToken

        refresh = request.data.get("refresh")
        if not refresh:
            return error_response(
                "Se requiere el refresh token.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        try:
            RefreshToken(refresh).blacklist()
        except TokenError:
            pass
        return success_response(data={}, message="Logged out")


class MeView(APIView):
    """
    Información del usuario autenticado.
    GET /api/v1/auth/me/
    """

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        serializer = UserSerializer(request.user)
        return success_response(data=serializer.data)


class AdminListUsersView(APIView):
    """
    Lista todos los usuarios del sistema.
    GET /api/v1/admin/users/
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request: Request) -> Response:
        from django.core.paginator import Paginator

        try:
            page_size = max(1, min(int(request.query_params.get("page_size", 20)), 100))
        except (ValueError, TypeError):
            return error_response("page_size debe ser un entero positivo.", status_code=status.HTTP_400_BAD_REQUEST)

        user_status = request.query_params.get("status")
        if user_status not in (None, "", "active", "inactive"):
            return error_response("status debe ser 'active' o 'inactive'.", status_code=status.HTTP_400_BAD_REQUEST)

        users = get_all_users(search=request.query_params.get("search"), status=user_status or None)
        page_num = request.query_params.get("page", 1)
        paginator = Paginator(users, page_size)
        page = paginator.get_page(page_num)
        serializer = AdminUserSerializer(page.object_list, many=True)
        return success_response(
            data={
                "count": paginator.count,
                "num_pages": paginator.num_pages,
                "results": serializer.data,
            },
            message="Users retrieved",
        )

    def post(self, request: Request) -> Response:
        serializer = AdminCreateUserSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                message="Validation error",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        try:
            user = AdminUserService.create_user(serializer.validated_data)
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return created_response(data=AdminUserSerializer(user).data, message="User created")


class AdminBulkDeleteUsersView(APIView):
    """
    Elimina lógicamente varios usuarios a la vez (selección múltiple en el
    panel admin).
    POST /api/v1/admin/users/bulk-delete/
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request: Request) -> Response:
        serializer = BulkDeleteUsersSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                message="Validation error",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        result = AdminUserService.delete_users(
            [str(user_id) for user_id in serializer.validated_data["user_ids"]],
            requesting_user=request.user,
        )
        return success_response(data=result, message="Bulk delete processed")


class AdminRetrieveUserView(APIView):
    """
    Detalle y eliminación de un usuario.
    GET    /api/v1/admin/users/{user_id}/
    DELETE /api/v1/admin/users/{user_id}/
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request: Request, user_id) -> Response:
        user = get_user_by_id(str(user_id))
        if not user:
            return error_response("User not found", status_code=status.HTTP_404_NOT_FOUND)
        serializer = AdminUserSerializer(user)
        return success_response(data=serializer.data, message="User retrieved")

    def delete(self, request: Request, user_id) -> Response:
        user = get_user_by_id(str(user_id))
        if not user:
            return error_response("User not found", status_code=status.HTTP_404_NOT_FOUND)

        try:
            AdminUserService.delete_user(user, request.user)
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return success_response(data={}, message="User deleted")


class AdminCustomerPaymentHistoryView(APIView):
    """
    Historial consolidado de pagos de un cliente.
    GET /api/v1/admin/users/{user_id}/payments/
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request: Request, user_id) -> Response:
        from decimal import Decimal

        from django.db.models import Count, Max, Sum

        from apps.payments.models import Payment, PaymentStatus

        user = get_user_by_id(str(user_id))
        if not user:
            return error_response("User not found", status_code=status.HTTP_404_NOT_FOUND)

        payments = (
            Payment.objects.filter(
                order__customer=user,
                payment_status=PaymentStatus.CONFIRMED,
                is_deleted=False,
                order__is_deleted=False,
            )
            .exclude(payment_type="REFUND")
            .select_related("order")
            .order_by("-created_at")
        )

        agg = payments.aggregate(
            total_paid=Sum("amount"),
            total_orders=Count("order_id", distinct=True),
            last_payment_at=Max("created_at"),
        )
        # Ticket promedio por pedido (no por pago: anticipo + saldo son 2 pagos del mismo pedido).
        total_paid = Decimal(agg["total_paid"] or 0).quantize(Decimal("0.01"))
        orders = agg["total_orders"] or 0
        average_ticket = (total_paid / orders).quantize(Decimal("0.01")) if orders else Decimal("0.00")

        from apps.payments.serializers import PaymentSerializer

        serializer = PaymentSerializer(payments[:50], many=True, context={"request": request})

        return success_response(
            data={
                "total_paid": str(total_paid),
                "total_orders": orders,
                "average_ticket": str(average_ticket),
                "last_payment_at": agg["last_payment_at"].isoformat() if agg["last_payment_at"] else None,
                "payments": serializer.data,
            },
            message="Customer payment history retrieved",
        )


class AdminReactivateUserView(APIView):
    """
    Reactiva un usuario eliminado o desactivado.
    PUT /api/v1/admin/users/{user_id}/reactivate/
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def put(self, request: Request, user_id) -> Response:
        try:
            user = AdminUserService.reactivate_user(str(user_id))
        except LookupError as e:
            return error_response(str(e), status_code=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return error_response(str(e), status_code=status.HTTP_400_BAD_REQUEST)

        return success_response(data=AdminUserSerializer(user).data, message="User reactivated")


class AdminUpdateUserRoleView(APIView):
    """
    Cambia el rol de un usuario (CUSTOMER ↔ ADMIN).
    PUT /api/v1/admin/users/{user_id}/role/
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def put(self, request: Request, user_id) -> Response:
        serializer = UpdateUserRoleSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                message="Validation error",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        user = get_user_by_id(str(user_id))
        if not user:
            return error_response("User not found", status_code=status.HTTP_404_NOT_FOUND)

        # Un admin no puede cambiar su propio rol — evita bloqueo accidental.
        if user.id == request.user.id:
            return error_response(
                "No puedes cambiar tu propio rol.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        new_role = serializer.validated_data["role"]
        user.role = new_role
        # is_staff controla acceso al panel Django — se sincroniza con el rol.
        user.is_staff = new_role == UserRole.ADMIN
        user.save(update_fields=["role", "is_staff", "updated_at"])

        logger.info("Rol de usuario %s cambiado a %s por %s", user.phone, new_role, request.user.phone)

        return success_response(
            data=AdminUserSerializer(user).data,
            message="User role updated",
        )
