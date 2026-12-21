"""
Genera un par de llaves VAPID para notificaciones push.
Ejecutar: python manage.py generate_vapid_keys
"""

import base64

from cryptography.hazmat.primitives import serialization
from django.core.management.base import BaseCommand
from py_vapid import Vapid02


class Command(BaseCommand):
    help = "Genera un par de llaves VAPID para Web Push y las imprime listas para copiar al .env."

    def handle(self, *args, **options):
        vapid = Vapid02()
        vapid.generate_keys()

        private_bytes = vapid.private_key.private_numbers().private_value.to_bytes(32, "big")
        private_key = base64.urlsafe_b64encode(private_bytes).rstrip(b"=").decode()

        public_bytes = vapid.public_key.public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.UncompressedPoint,
        )
        public_key = base64.urlsafe_b64encode(public_bytes).rstrip(b"=").decode()

        self.stdout.write(self.style.SUCCESS("Agrega esto a tu .env:\n"))
        self.stdout.write(f"VAPID_PUBLIC_KEY={public_key}")
        self.stdout.write(f"VAPID_PRIVATE_KEY={private_key}")
        self.stdout.write("VAPID_CLAIM_EMAIL=tu-correo@ejemplo.com")
