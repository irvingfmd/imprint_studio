"""
Configuración principal de Django para Tonko.

Zona horaria: America/Mexico_City
Moneda: MXN
Autenticación: JWT (login con contraseña) o LOCAL_NO_LOGIN en uso local
"""

import os
import sys
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

# ============================================================
# Rutas
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

# ============================================================
# Seguridad
# ============================================================

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "insecure-dev-key-cambiar-en-produccion")

DEBUG = os.environ.get("DEBUG", "False") == "True"

# En producción, exigir una clave secreta real.
if not DEBUG and SECRET_KEY == "insecure-dev-key-cambiar-en-produccion":
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY debe configurarse en producción. "
        'Genera una clave segura con: python -c "import secrets; print(secrets.token_hex(50))"'
    )

ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

# ============================================================
# Aplicaciones
# ============================================================

INSTALLED_APPS = [
    # Apps internas — van antes de django.contrib.auth
    "apps.authentication",
    "apps.configuration",
    "apps.orders",
    "apps.quotes",
    "apps.payments",
    "apps.production",
    "apps.shipping",
    "apps.notifications",
    "apps.faq",
    "apps.catalog",
    "apps.reviews",
    "apps.materials",
    "apps.loyalty",
    # Django core
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Terceros
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "django_apscheduler",
]

# ============================================================
# CRÍTICO: Modelo de usuario personalizado.
# Debe definirse antes de la primera migración.
# No puede cambiarse después sin resetear la base de datos.
# ============================================================

AUTH_USER_MODEL = "authentication.User"

# ============================================================
# Middleware
# ============================================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# ============================================================
# URLs
# ============================================================

ROOT_URLCONF = "config.urls"

# ============================================================
# Templates
# ============================================================

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ============================================================
# WSGI
# ============================================================

WSGI_APPLICATION = "config.wsgi.application"

# ============================================================
# Base de datos
# Desarrollo: SQLite (USE_SQLITE=true en .env)
# Producción: PostgreSQL obligatorio
# ============================================================

if os.environ.get("USE_SQLITE") == "true":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME", "tonko"),
            "USER": os.environ.get("DB_USER", "postgres"),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", "localhost"),
            "PORT": os.environ.get("DB_PORT", "5432"),
        }
    }

# ============================================================
# Cache — respaldada por la base de datos, no en memoria.
# Los throttles de DRF (login, cotizador público) usan el cache
# default de Django; con gunicorn --workers > 1 (ver 10-vps-setup-guide.md)
# cada worker tendría su propia memoria y el límite sería fácil de saltar
# rotando entre workers. DatabaseCache comparte el contador entre todos los
# workers sin agregar Redis — requiere `python manage.py createcachetable`
# una sola vez (ver guía de despliegue).
# ============================================================

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
    }
}

# ============================================================
# Contraseñas
# ============================================================

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ============================================================
# Internacionalización
# ============================================================

LANGUAGE_CODE = "es-mx"
TIME_ZONE = "America/Mexico_City"
USE_I18N = True
USE_TZ = True

# ============================================================
# Archivos estáticos
# ============================================================

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# ============================================================
# Clave primaria por defecto
# ============================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

DATA_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024  # 20 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024

# ============================================================
# Django REST Framework
# ============================================================

# Uso local sin inicio de sesión: toda petición entra como el primer admin.
# Solo se permite con DEBUG=True para que nunca quede abierta en producción.
# Las pruebas siempre usan JWT, aunque el .env local tenga la bandera activa.
LOCAL_NO_LOGIN = os.environ.get("LOCAL_NO_LOGIN", "False") == "True" and "pytest" not in sys.modules
if LOCAL_NO_LOGIN and not DEBUG:
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured("LOCAL_NO_LOGIN solo puede activarse con DEBUG=True.")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "core.authentication.LocalAdminAuthentication"
        if LOCAL_NO_LOGIN
        else "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "EXCEPTION_HANDLER": "core.exceptions.handler.custom_exception_handler",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_THROTTLE_RATES": {
        "login": "10/hour",
        "quote_estimate": "20/hour",
    },
}

# ============================================================
# SimpleJWT
# ============================================================

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=int(os.environ.get("JWT_ACCESS_MINUTES", 15))),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=int(os.environ.get("JWT_REFRESH_DAYS", 7))),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

# ============================================================
# CORS
# ============================================================

CORS_ALLOWED_ORIGINS = os.environ.get(
    "CORS_ALLOWED_ORIGINS",
    "http://localhost:5173",
).split(",")

CORS_ALLOW_CREDENTIALS = True

CSRF_TRUSTED_ORIGINS = os.environ.get(
    "CSRF_TRUSTED_ORIGINS",
    "http://localhost:5173",
).split(",")

# ============================================================
# APScheduler
# ============================================================

APSCHEDULER_DATETIME_FORMAT = "N j, Y, f:s a"
APSCHEDULER_RUN_NOW_TIMEOUT = 25  # segundos

# ============================================================
# Cloudinary
# ============================================================

CLOUDINARY_STORAGE = {
    "CLOUD_NAME": os.environ.get("CLOUDINARY_CLOUD_NAME", ""),
    "API_KEY": os.environ.get("CLOUDINARY_API_KEY", ""),
    "API_SECRET": os.environ.get("CLOUDINARY_API_SECRET", ""),
}

# ============================================================
# WhatsApp
# ============================================================

WHATSAPP_ACCESS_TOKEN = os.environ.get("WHATSAPP_ACCESS_TOKEN", "")
WHATSAPP_PHONE_ID = os.environ.get("WHATSAPP_PHONE_ID", "")

# ============================================================
# Email (SMTP)
# ============================================================

EMAIL_BACKEND = os.environ.get("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "True").lower() == "true"
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "Tonko <noreply@tonko.mx>")

# ============================================================
# Brevo (legacy — se mantiene si alguien lo usa directamente)
# ============================================================

BREVO_API_KEY = os.environ.get("BREVO_API_KEY", "")

# ============================================================
# Logging
# ============================================================

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": os.environ.get("DJANGO_LOG_LEVEL", "INFO"),
            "propagate": False,
        },
        "apps": {
            "handlers": ["console"],
            "level": "DEBUG" if DEBUG else "INFO",
            "propagate": False,
        },
    },
}

# ============================================================
# Sentry — monitoreo de errores en producción
# ============================================================
# Sin SENTRY_DSN configurado, esto no hace nada (ni un import fallido rompe
# el arranque): el proyecto no depende de tener una cuenta de Sentry para
# funcionar. En cuanto se agregue SENTRY_DSN al .env, cualquier error 500 en
# producción llega a Sentry automáticamente — hoy solo quedaba en el log de
# consola, que nadie revisa.
SENTRY_DSN = os.environ.get("SENTRY_DSN", "")
if SENTRY_DSN:
    import sentry_sdk
    from sentry_sdk.integrations.django import DjangoIntegration
    from sentry_sdk.integrations.logging import LoggingIntegration

    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[
            DjangoIntegration(),
            # Los logger.error(...) ya existentes en el código (ej. jobs del
            # scheduler, servicios) se reportan a Sentry sin tener que
            # agregar código nuevo en cada lugar.
            LoggingIntegration(level=None, event_level="ERROR"),
        ],
        environment="production" if not DEBUG else "development",
        # Sin tracing/profiling de performance por defecto — solo errores.
        # Subir esto consume la cuota gratuita mucho más rápido.
        traces_sample_rate=0.0,
        send_default_pii=False,
    )

# ============================================================
# Notificaciones push (Web Push API)
# ============================================================
# Sin VAPID_PUBLIC_KEY/VAPID_PRIVATE_KEY configuradas, WebPushService no
# hace nada (mismo patrón que SENTRY_DSN arriba) — el
# proyecto no depende de tener push activo para funcionar. Generar el par
# de llaves con: python manage.py generate_vapid_keys
VAPID_PUBLIC_KEY = os.environ.get("VAPID_PUBLIC_KEY", "")
VAPID_PRIVATE_KEY = os.environ.get("VAPID_PRIVATE_KEY", "")
VAPID_CLAIM_EMAIL = os.environ.get("VAPID_CLAIM_EMAIL", "contacto@tonko.mx")

# ============================================================
# Seguridad adicional para producción
# ============================================================

if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 31_536_000  # 1 año
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    X_FRAME_OPTIONS = "DENY"
