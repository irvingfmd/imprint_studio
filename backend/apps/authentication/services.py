"""
Servicios de la app authentication.

Contiene toda la lógica de negocio para registro,
generación y verificación de OTP, y autenticación JWT.
"""

import hashlib
import hmac
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from apps.authentication.models import OTPCode, User


def _hash_otp(code: str) -> str:
    """
    Devuelve el HMAC-SHA256 del código OTP usando SECRET_KEY como clave.
    Nunca se almacena el código en claro.
    """
    key = settings.SECRET_KEY.encode("utf-8")
    return hmac.new(key, code.encode("utf-8"), hashlib.sha256).hexdigest()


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
        user enumeration (el cliente ya registrado simplemente continúa
        al flujo de OTP para iniciar sesión).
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


class OTPService:
    """
    Gestiona la generación y verificación de códigos OTP.
    """

    def generate_and_send(self, phone: str) -> OTPCode | None:
        """
        Genera un nuevo código OTP e invalida los anteriores.
        En desarrollo imprime el código en consola.
        En producción lo envía por WhatsApp.
        Retorna None silenciosamente si el teléfono no está registrado
        (evita user enumeration: la vista siempre responde 200).
        """
        # No revelar si el teléfono existe o no — responder siempre 200.
        if not User.objects.filter(phone=phone, is_active=True).exists():
            if settings.DEBUG:
                print(f"\n[DEV] OTP ignorado — teléfono no registrado: {phone}\n", flush=True)
            logger.info("OTP solicitado para teléfono no registrado: %s", phone)
            return None

        # Invalidar códigos anteriores del mismo teléfono.
        OTPCode.objects.filter(
            phone=phone,
            is_used=False,
        ).update(is_used=True)

        # Generar código de 6 dígitos.
        code = self._generate_code()

        # Calcular expiración.
        expiry_minutes = getattr(settings, "OTP_EXPIRY_MINUTES", 10)
        expires_at = timezone.now() + timedelta(minutes=expiry_minutes)

        # Guardar hash — nunca el código en claro.
        otp = OTPCode.objects.create(
            phone=phone,
            code=_hash_otp(code),
            expires_at=expires_at,
        )

        # Enviar el código en claro al usuario.
        self._send(phone, code)

        # Adjuntar código en claro para que la vista lo exponga en modo DEBUG.
        otp._raw_code = code
        return otp

    def verify(self, phone: str, code: str) -> User:
        """
        Verifica el código OTP y retorna el usuario autenticado.
        Lanza ValueError si el código es inválido.
        """
        max_attempts = getattr(settings, "OTP_MAX_ATTEMPTS", 5)

        # Buscar código activo más reciente.
        otp = (
            OTPCode.objects.filter(
                phone=phone,
                is_used=False,
            )
            .order_by("-created_at")
            .first()
        )

        if not otp:
            raise ValueError("No existe un código OTP activo para este teléfono.")

        if otp.is_expired:
            raise ValueError("El código OTP ha expirado.")

        if otp.attempts >= max_attempts:
            raise ValueError("Demasiados intentos fallidos. Solicita un nuevo código.")

        # Comparación en tiempo constante contra el hash almacenado.
        if not hmac.compare_digest(otp.code, _hash_otp(code)):
            # Registrar intento fallido.
            otp.attempts += 1
            otp.save(update_fields=["attempts"])
            intentos_restantes = max_attempts - otp.attempts
            raise ValueError(f"Código incorrecto. Te quedan {intentos_restantes} intentos.")

        # Marcar como usado.
        otp.is_used = True
        otp.used_at = timezone.now()
        otp.save(update_fields=["is_used", "used_at"])

        # Obtener usuario.
        try:
            user = User.objects.get(phone=phone, is_active=True)
        except User.DoesNotExist:
            raise ValueError("No existe una cuenta activa con este teléfono.")

        logger.info("OTP verificado correctamente: %s", phone)
        return user

    def _generate_code(self) -> str:
        """
        Genera un código numérico de 6 dígitos usando CSPRNG.
        """
        return str(secrets.randbelow(1_000_000)).zfill(6)

    def _send(self, phone: str, code: str) -> None:
        """
        Envía el código OTP al teléfono.
        En desarrollo lo imprime en consola.
        En producción usa WhatsApp Business API.
        """
        if settings.DEBUG:
            # En desarrollo mostramos el código directamente en stdout.
            print("\n" + "=" * 40, flush=True)
            print("  OTP DEVELOPMENT MODE", flush=True)
            print(f"  Teléfono : {phone}", flush=True)
            print(f"  Código   : {code}", flush=True)
            print("=" * 40 + "\n", flush=True)
            logger.info("OTP para %s: %s", phone, code)
        else:
            # En producción enviar por WhatsApp. Sin credenciales configuradas
            # (WHATSAPP_ACCESS_TOKEN/WHATSAPP_PHONE_ID), WhatsAppService hace
            # no-op y solo registra el intento — no lanza error para no
            # romper el flujo de registro/login mientras se tramita Meta
            # Business API.
            from apps.notifications.services import WhatsAppService

            expiry_minutes = getattr(settings, "OTP_EXPIRY_MINUTES", 10)
            message = (
                f"Tu código de verificación de IMPRINT Studio es: {code}\n"
                f"Vence en {expiry_minutes} minutos. No lo compartas con nadie."
            )
            WhatsAppService.send_message(phone, message)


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
