"""Tests de vistas para la app notifications."""

import pytest
from rest_framework.test import APIClient

from apps.notifications.models import PushSubscription

VAPID_URL = "/api/v1/notifications/vapid-public-key/"
SUBSCRIPTIONS_URL = "/api/v1/notifications/push-subscriptions/"


@pytest.mark.django_db
class TestVapidPublicKeyView:
    def test_sin_configurar_devuelve_enabled_false(self, auth_client, settings):
        settings.VAPID_PUBLIC_KEY = ""
        resp = auth_client.get(VAPID_URL)
        assert resp.status_code == 200
        assert resp.data["data"]["enabled"] is False

    def test_configurado_devuelve_la_llave(self, auth_client, settings):
        settings.VAPID_PUBLIC_KEY = "fake-public-key"
        resp = auth_client.get(VAPID_URL)
        assert resp.data["data"]["public_key"] == "fake-public-key"
        assert resp.data["data"]["enabled"] is True

    def test_sin_token_devuelve_401(self, api_client):
        resp = api_client.get(VAPID_URL)
        assert resp.status_code == 401


@pytest.mark.django_db
class TestPushSubscriptionView:
    def _payload(self, endpoint="https://fcm.googleapis.com/fcm/send/abc123"):
        return {
            "endpoint": endpoint,
            "keys": {"p256dh": "fake-p256dh", "auth": "fake-auth"},
        }

    def test_crea_suscripcion(self, auth_client, customer):
        resp = auth_client.post(SUBSCRIPTIONS_URL, self._payload(), format="json")
        assert resp.status_code == 201
        assert PushSubscription.objects.filter(user=customer).count() == 1

    def test_reenviar_mismo_endpoint_no_duplica(self, auth_client, customer):
        auth_client.post(SUBSCRIPTIONS_URL, self._payload(), format="json")
        auth_client.post(SUBSCRIPTIONS_URL, self._payload(), format="json")
        assert PushSubscription.objects.filter(user=customer).count() == 1

    def test_mismo_endpoint_se_reasigna_a_nuevo_usuario(self, auth_client, admin_user):
        # auth_client y admin_client comparten la misma instancia de
        # APIClient (ambas dependen del fixture api_client) — para tener dos
        # identidades autenticadas a la vez en un mismo test hace falta un
        # segundo cliente independiente, no el fixture admin_client.
        payload = self._payload()
        auth_client.post(SUBSCRIPTIONS_URL, payload, format="json")

        other_client = APIClient()
        other_client.force_authenticate(user=admin_user)
        other_client.post(SUBSCRIPTIONS_URL, payload, format="json")

        sub = PushSubscription.objects.get(endpoint=payload["endpoint"])
        assert sub.user_id == admin_user.id

    def test_sin_token_devuelve_401(self, api_client):
        resp = api_client.post(SUBSCRIPTIONS_URL, self._payload(), format="json")
        assert resp.status_code == 401

    def test_elimina_su_propia_suscripcion(self, auth_client, customer):
        payload = self._payload()
        auth_client.post(SUBSCRIPTIONS_URL, payload, format="json")
        resp = auth_client.delete(SUBSCRIPTIONS_URL, {"endpoint": payload["endpoint"]}, format="json")
        assert resp.status_code == 200
        assert not PushSubscription.objects.filter(endpoint=payload["endpoint"]).exists()

    def test_no_puede_eliminar_suscripcion_de_otro_usuario(self, auth_client, admin_user):
        payload = self._payload()
        other_client = APIClient()
        other_client.force_authenticate(user=admin_user)
        other_client.post(SUBSCRIPTIONS_URL, payload, format="json")

        auth_client.delete(SUBSCRIPTIONS_URL, {"endpoint": payload["endpoint"]}, format="json")

        assert PushSubscription.objects.filter(endpoint=payload["endpoint"], user=admin_user).exists()
