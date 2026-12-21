"""
Servicios de la app authentication.

Contiene la lógica de negocio para dar de alta clientes,
administrar usuarios y autenticación JWT.
"""

import logging

from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from apps.authentication.models import User, UserRole




logger = logging.getLogger(__name__)


class RegisterService:
    """
    Gestiona el registro de nuevos usuarios.
    """

    def register(self, validated_data: dict) -> User:
        """
        Crea un nuevo usuario cliente.
        Si el teléfono ya está registrado, no hace nada y retorna la cuenta
        existente — la vista responde igual en ambos casos para evitar
        user enumeration.
        """
        existing = User.objects.filter(phone=validated_data["phone"]).first()
        if existing:
            logger.info("Registro repetido ignorado: %s", existing.phone)
            return existing

        # El email es un dato secundario (no es USERNAME_FIELD). Si ya
        # pertenece a otra cuenta, se registra sin él en vez de revelar
        # qué correos existen en el sistema.
        email = validated_data.get("email")
        if email and User.objects.filter(email=email).exists():
            email = None

        user = User.objects.create_user(
            phone=validated_data["phone"],
            first_name=validated_data["first_name"],
            last_name=validated_data.get("last_name", ""),
            email=email,
        )

        logger.info("Usuario registrado: %s", user.phone)
        return user


class AdminUserService:
    """
    Alta y baja de usuarios desde el panel admin — a diferencia de
    RegisterService (que evita revelar si un teléfono ya existe, pensado
    para flujos donde quien pregunta no es de confianza), aquí el llamante
    ya es admin autenticado: un teléfono/correo duplicado se reporta como
    error claro en vez de absorberse en silencio.
    """

    @staticmethod
    def create_user(validated_data: dict) -> User:
        phone = validated_data["phone"]
        email = validated_data.get("email")
        role = validated_data.get("role", UserRole.CUSTOMER)

        existing = User.objects.filter(phone=phone).first()
        if existing and not existing.is_deleted:
            raise ValueError(f"Ya existe un usuario con ese teléfono: {existing.first_name} {existing.last_name}".strip() + ".")

        # Un correo solo choca con otra cuenta distinta a la que se va a reactivar.
        email_owner = User.objects.filter(email=email).exclude(pk=existing.pk if existing else None).first() if email else None
        if email_owner:
            estado = " (eliminado)" if email_owner.is_deleted else ""
            raise ValueError(f"Ya existe un usuario{estado} con ese correo: {email_owner.first_name} ({email_owner.phone}).")

        if existing:
            # Baja lógica previa: se reactiva la misma cuenta para no perder su historial de pedidos.
            existing.first_name = validated_data["first_name"]
            existing.last_name = validated_data.get("last_name", "")
            existing.email = email
            existing.is_deleted = False
            existing.deleted_at = None
            existing.is_active = True
            existing.role = role
            existing.is_staff = role == UserRole.ADMIN
            existing.save()
            logger.info("Usuario reactivado por admin: %s (%s)", existing.phone, role)
            return existing

        user = User.objects.create_user(
            phone=phone,
            first_name=validated_data["first_name"],
            last_name=validated_data.get("last_name", ""),
            email=email,
        )
        if role == UserRole.ADMIN:
            user.role = UserRole.ADMIN
            user.is_staff = True
            user.save(update_fields=["role", "is_staff"])

        logger.info("Usuario creado por admin: %s (%s)", user.phone, role)
        return user

    @staticmethod
    def reactivate_user(user_id: str) -> User:
        """
        Revierte una baja lógica o una desactivación: el usuario vuelve a la
        lista y a poder iniciar sesión, con los mismos datos e historial.
        """
        user = User.objects.filter(pk=user_id).first()
        if not user:
            raise LookupError("Usuario no encontrado.")
        if user.is_active and not user.is_deleted:
            raise ValueError("Este usuario ya está activo.")

        user.is_active = True
        user.is_deleted = False
        user.deleted_at = None
        user.save(update_fields=["is_active", "is_deleted", "deleted_at", "updated_at"])
        logger.info("Usuario reactivado por admin: %s", user.phone)
        return user

    @staticmethod
    def delete_user(user: User, requesting_user: User) -> None:
        """
        Baja lógica — nunca física: Order/Review/DiscountRedemption.customer
        son on_delete=RESTRICT, así que un DELETE real fallaría o rompería
        el historial del negocio en cuanto el usuario tuviera un solo
        pedido. is_active=False además bloquea el login de
        inmediato, no solo lo oculta de la lista admin.
        """
        if user.id == requesting_user.id:
            raise ValueError("No puedes eliminar tu propia cuenta.")

        user.is_deleted = True
        user.is_active = False
        user.deleted_at = timezone.now()
        user.save(update_fields=["is_deleted", "is_active", "deleted_at", "updated_at"])
        logger.info("Usuario eliminado por admin: %s", user.phone)

    @staticmethod
    def delete_users(user_ids: list[str], requesting_user: User) -> dict:
        """
        Elimina varios usuarios a la vez (selección múltiple en el panel
        admin) — no es una sola transacción: cada usuario se borra de
        forma independiente con delete_user(), así que si uno falla (es el
        propio admin, no existe) los demás igual se eliminan. Mismo patrón
        que OrderService.delete_orders().
        """
        deleted: list[str] = []
        failed: list[dict] = []
        for user_id in user_ids:
            try:
                user = User.objects.get(pk=user_id, is_deleted=False)
            except User.DoesNotExist:
                failed.append({"id": str(user_id), "reason": "Usuario no encontrado o ya eliminado."})
                continue
            try:
                AdminUserService.delete_user(user, requesting_user)
                deleted.append(str(user_id))
            except ValueError as e:
                failed.append({"id": str(user_id), "reason": str(e)})
        return {"deleted": deleted, "failed": failed}




class JWTService:
    """
    Genera tokens JWT para usuarios autenticados.
    """

    def generate_tokens(self, user: User) -> dict:
        """
        Genera access y refresh token para el usuario.
        """
        refresh = RefreshToken.for_user(user)

        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }
