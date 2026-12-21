"""
Serializers de la app authentication.

Validan y serializan los datos de entrada y salida
para el login con contraseña, JWT y la administración de usuarios. Sin auto-registro público — los clientes
los da de alta el admin desde el panel (ver AdminOrderCreateView).
"""

from rest_framework import serializers

from apps.authentication.models import User, UserRole
from core.phone import normalize_mx_phone


class LoginSerializer(serializers.Serializer):
    """
    Login por teléfono + contraseña — solo para el admin. Decisión
    explícita del usuario (2026-10-16): ningún cliente inicia sesión en el
    sitio (se le notifica por WhatsApp, el admin actúa en su nombre), así
    que el OTP ya no hace falta ni siquiera para el admin — una contraseña
    es más simple y no depende de la API de WhatsApp Business.
    Endpoint: POST /api/v1/auth/login/
    """

    phone = serializers.CharField(max_length=20)
    password = serializers.CharField(write_only=True, trim_whitespace=False)






class UserSerializer(serializers.ModelSerializer):
    """
    Serializer para mostrar información del usuario autenticado.
    Endpoint: GET /api/v1/auth/me/
    """

    permissions = serializers.SerializerMethodField()

    def get_permissions(self, obj: User) -> list[str]:
        if obj.is_admin:
            return [
                "view_all_orders",
                "create_quote",
                "confirm_payment",
                "reject_payment",
                "process_refund",
                "change_order_status",
                "manage_shipments",
                "manage_configuration",
                "view_dashboard",
                "manage_users",
            ]
        return [
            "create_order",
            "view_own_orders",
            "view_own_quotes",
            "download_quote_pdf",
            "upload_files",
            "upload_payment_proof",
            "view_own_payments",
            "manage_addresses",
            "request_cancellation",
        ]

    class Meta:
        model = User
        fields = [
            "id",
            "phone",
            "email",
            "first_name",
            "last_name",
            "role",
            "permissions",
        ]
        read_only_fields = fields


class AdminUserSerializer(serializers.ModelSerializer):
    """
    Serializer para listar y ver detalle de usuarios desde el panel admin.
    """

    class Meta:
        model = User
        fields = [
            "id",
            "phone",
            "email",
            "first_name",
            "last_name",
            "role",
            "is_active",
            "is_deleted",
            "created_at",
        ]
        read_only_fields = fields


class AdminCreateUserSerializer(serializers.Serializer):
    """
    Serializer para dar de alta un usuario desde el panel admin.
    Endpoint: POST /api/v1/admin/users/
    """

    phone = serializers.CharField(max_length=20)
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    email = serializers.EmailField(required=False, allow_null=True, allow_blank=True, default=None)
    role = serializers.ChoiceField(choices=UserRole.choices, default=UserRole.CUSTOMER)

    def validate_phone(self, value: str) -> str:
        try:
            return normalize_mx_phone(value)
        except ValueError as e:
            raise serializers.ValidationError(str(e))

    def validate_email(self, value: str | None) -> str | None:
        return value or None


class UpdateUserRoleSerializer(serializers.Serializer):
    """
    Serializer para cambiar el rol de un usuario.
    Endpoint: PUT /api/v1/admin/users/{user_id}/role/
    """

    role = serializers.ChoiceField(choices=UserRole.choices)


class BulkDeleteUsersSerializer(serializers.Serializer):
    """
    Endpoint: POST /api/v1/admin/users/bulk-delete/
    """

    user_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1,
        max_length=200,
    )
