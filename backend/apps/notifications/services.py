"""
Servicios de notificaciones para Tonko.

WhatsAppService: mensajes vía WhatsApp Business Cloud API.
EmailService: correos vía django.core.mail (SMTP configurable).
NotificationService: notificaciones de negocio de alto nivel.

En desarrollo (console backend), los emails se imprimen en consola.
En producción, configurar EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend.
"""

import logging

import requests
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


class WhatsAppService:
    """Envía mensajes de texto por WhatsApp Business Cloud API."""

    BASE_URL = "https://graph.facebook.com/v18.0"

    @classmethod
    def send_message(cls, to_phone: str, message: str) -> bool:
        """
        Envía un mensaje de texto a un número en formato E.164.
        Sin credenciales configuradas, registra en log (modo desarrollo).
        """
        token = getattr(settings, "WHATSAPP_ACCESS_TOKEN", "")
        phone_id = getattr(settings, "WHATSAPP_PHONE_ID", "")

        if not token or not phone_id:
            logger.info("[WhatsApp DEV] Para: %s | %s", to_phone, message)
            return True

        try:
            response = requests.post(
                f"{cls.BASE_URL}/{phone_id}/messages",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
                json={
                    "messaging_product": "whatsapp",
                    "to": to_phone,
                    "type": "text",
                    "text": {"body": message},
                },
                timeout=10,
            )
            response.raise_for_status()
            logger.info("WhatsApp enviado a %s", to_phone)
            return True
        except Exception as exc:
            logger.error("Error enviando WhatsApp a %s: %s", to_phone, exc)
            return False


class EmailService:
    """Envía correos electrónicos vía django.core.mail (SMTP configurable)."""

    @classmethod
    def send_email(cls, to_email: str, subject: str, body: str, to_name: str = "") -> bool:
        """
        Envía un correo usando el backend de email configurado en Django.
        En desarrollo (console backend) se imprime en consola.
        """
        try:
            send_mail(
                subject=subject,
                message=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[to_email],
                fail_silently=False,
            )
            logger.info("Email enviado a %s", to_email)
            return True
        except Exception as exc:
            logger.error("Error enviando email a %s: %s", to_email, exc)
            return False


class WebPushService:
    """
    Notificaciones push del navegador (Web Push API) — canal adicional para
    que el cliente/admin se entere de un cambio sin tener que entrar a la
    plataforma. Sin VAPID_PUBLIC_KEY/VAPID_PRIVATE_KEY configuradas en el
    .env, esto no hace nada (mismo patrón que ANTHROPIC_API_KEY/SENTRY_DSN
    — el proyecto no depende de tenerlas para funcionar). Generarlas con:
    python manage.py generate_vapid_keys
    """

    @classmethod
    def is_configured(cls) -> bool:
        return bool(settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY)

    @classmethod
    def send_to_user(cls, user, title: str, body: str) -> None:
        if not cls.is_configured():
            return

        import json

        from pywebpush import WebPushException, webpush

        from .selectors import get_subscriptions_for_user

        subscriptions = get_subscriptions_for_user(str(user.id))
        for sub in subscriptions:
            try:
                webpush(
                    subscription_info={
                        "endpoint": sub.endpoint,
                        "keys": {"p256dh": sub.p256dh_key, "auth": sub.auth_key},
                    },
                    data=json.dumps({"title": title, "body": body}),
                    vapid_private_key=settings.VAPID_PRIVATE_KEY,
                    vapid_claims={"sub": f"mailto:{settings.VAPID_CLAIM_EMAIL}"},
                )
            except WebPushException as exc:
                # 404/410: el navegador invalidó esa suscripción (el usuario
                # desinstaló la PWA, borró datos del sitio, etc.) — se limpia
                # en vez de seguir intentando enviarle para siempre.
                status_code = exc.response.status_code if exc.response is not None else None
                if status_code in (404, 410):
                    sub.delete()
                else:
                    logger.error("Error enviando push a %s: %s", user.id, exc)


class NotificationService:
    """
    Notificaciones de negocio de alto nivel.
    Canal primario: WhatsApp (autenticación por teléfono).
    Canal secundario: email, solo si el cliente tiene uno registrado.
    Los errores de envío no propagan excepciones — se registran en log.
    """

    @classmethod
    def _notify_customer(cls, order, message: str, email_subject: str) -> None:
        """Envía la notificación por WhatsApp, email y push (los que apliquen)."""
        customer = order.customer
        WhatsAppService.send_message(customer.phone, message)
        if customer.email:
            EmailService.send_email(
                to_email=customer.email,
                subject=email_subject,
                body=message,
                to_name=customer.first_name,
            )
        WebPushService.send_to_user(customer, email_subject, message)

    @classmethod
    def notify_quote_ready(cls, order) -> None:
        """Cotización generada y lista para que el cliente la revise."""
        msg = (
            f"Hola {order.customer.first_name}, tu cotización para «{order.title}» ya está lista. "
            "En un momento te mando el PDF por WhatsApp para que la revises."
        )
        cls._notify_customer(order, msg, f"Tu cotización está lista — {order.title}")

    @classmethod
    def notify_payment_confirmed(cls, order) -> None:
        """Pago confirmado (anticipo, saldo o pago completo)."""
        msg = (
            f"Hola {order.customer.first_name}, tu pago para «{order.title}» fue confirmado. "
            "¡Estamos preparando tu pedido!"
        )
        cls._notify_customer(order, msg, f"Pago confirmado — {order.title}")

    @classmethod
    def notify_payment_rejected(cls, order) -> None:
        """Comprobante de pago rechazado por el administrador."""
        msg = (
            f"Hola {order.customer.first_name}, tu comprobante de pago para «{order.title}» "
            "no pudo verificarse. Por favor mándame otro comprobante por WhatsApp."
        )
        cls._notify_customer(order, msg, f"Comprobante rechazado — {order.title}")

    @classmethod
    def notify_order_ready(cls, order) -> None:
        """Pedido completamente liquidado y listo para entrega o recolección."""
        msg = (
            f"Hola {order.customer.first_name}, tu pedido «{order.title}» está listo. "
            "Puedes pasar a recogerlo o coordinar el envío con nosotros."
        )
        cls._notify_customer(order, msg, f"Tu pedido está listo — {order.title}")

    @classmethod
    def notify_balance_pending(cls, order) -> None:
        """Pedido listo pero con saldo pendiente por pagar."""
        msg = (
            f"Hola {order.customer.first_name}, tu pedido «{order.title}» está listo. "
            "Para coordinar la entrega realiza el pago del saldo restante."
        )
        cls._notify_customer(order, msg, f"Saldo pendiente — {order.title}")

    @classmethod
    def notify_order_cancelled(cls, order) -> None:
        """Pedido cancelado."""
        reason = order.cancellation_reason or "Sin especificar."
        msg = (
            f"Hola {order.customer.first_name}, tu pedido «{order.title}» fue cancelado. "
            f"Motivo: {reason} Si tienes dudas, contáctanos."
        )
        cls._notify_customer(order, msg, f"Pedido cancelado — {order.title}")

    @classmethod
    def notify_refund_processed(cls, order, amount) -> None:
        """Reembolso procesado y transferido fuera del sistema."""
        msg = (
            f"Hola {order.customer.first_name}, tu reembolso de ${amount} MXN "
            f"para «{order.title}» fue procesado. "
            "Recibirás el monto en los próximos días hábiles."
        )
        cls._notify_customer(order, msg, f"Reembolso procesado — {order.title}")

    @classmethod
    def notify_order_in_production(cls, order) -> None:
        """Pedido entró a impresión."""
        msg = (
            f"Hola {order.customer.first_name}, tu pedido «{order.title}» "
            "entró a producción. Te avisamos cuando esté listo."
        )
        cls._notify_customer(order, msg, f"En producción — {order.title}")

    @classmethod
    def notify_order_delivered(cls, order) -> None:
        """Pedido entregado al cliente."""
        msg = f"Hola {order.customer.first_name}, tu pedido «{order.title}» fue entregado. ¡Gracias por tu preferencia!"
        cls._notify_customer(order, msg, f"Pedido entregado — {order.title}")

    @classmethod
    def notify_deposit_reminder(cls, order, hours_remaining: int) -> None:
        """Recordatorio de anticipo pendiente antes del vencimiento."""
        msg = (
            f"Hola {order.customer.first_name}, tu anticipo para «{order.title}» "
            f"vence en {hours_remaining} horas. Realiza tu pago para que podamos "
            "iniciar la producción."
        )
        cls._notify_customer(order, msg, f"Recordatorio de anticipo — {order.title}")

    @classmethod
    def _notify_admins(cls, message: str, email_subject: str) -> None:
        """Envía un mensaje a todos los administradores activos."""
        from apps.authentication.models import User, UserRole

        admins = User.objects.filter(role=UserRole.ADMIN, is_active=True)
        for admin in admins:
            WhatsAppService.send_message(admin.phone, message)
            if admin.email:
                EmailService.send_email(
                    to_email=admin.email,
                    subject=email_subject,
                    body=message,
                    to_name=admin.first_name,
                )
            WebPushService.send_to_user(admin, email_subject, message)

    @classmethod
    def notify_loyalty_reward(cls, customer, discount_code) -> None:
        """Avisa al cliente que ganó un código de descuento por lealtad."""
        value = discount_code.discount_value
        pct = int(value) if value == value.to_integral_value() else value
        msg = (
            f"¡Felicidades {customer.first_name}! Por tus pedidos entregados con nosotros "
            f"ganaste un código de descuento del {pct}%: "
            f"{discount_code.code}. Úsalo en tu próxima cotización."
        )
        WhatsAppService.send_message(customer.phone, msg)
        if customer.email:
            EmailService.send_email(
                to_email=customer.email,
                subject="¡Ganaste un descuento por tu lealtad!",
                body=msg,
                to_name=customer.first_name,
            )
        WebPushService.send_to_user(customer, "¡Ganaste un descuento por tu lealtad!", msg)

    @classmethod
    def notify_admin_new_order(cls, order) -> None:
        """Notifica a los administradores que hay un nuevo pedido."""
        msg = (
            f"Nuevo pedido recibido: «{order.title}» "
            f"de {order.customer.first_name} ({order.customer.phone}). "
            f"Tipo: {order.request_type}."
        )
        cls._notify_admins(msg, f"Nuevo pedido — {order.title}")

    @classmethod
    def notify_admin_balance_overdue(cls, order, days_overdue: int) -> None:
        """
        Avisa a los administradores que un pedido lleva más de
        balance_deadline_days en PENDING_BALANCE sin liquidarse — requiere
        intervención humana, el sistema nunca cancela por saldo vencido
        (ver docs/business/06-payments-and-refunds.md).
        """
        msg = (
            f"Saldo pendiente vencido: «{order.title}» de {order.customer.first_name} "
            f"({order.customer.phone}) lleva {days_overdue} día(s) en espera de pago. "
            "Requiere seguimiento manual."
        )
        cls._notify_admins(msg, f"Saldo vencido — {order.title}")
