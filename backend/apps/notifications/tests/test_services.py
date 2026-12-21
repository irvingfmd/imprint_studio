"""Tests de WebPushService."""

from unittest.mock import MagicMock, patch

import pytest

from apps.notifications.models import PushSubscription
from apps.notifications.services import WebPushService


def _make_subscription(user, endpoint="https://fcm.googleapis.com/fcm/send/abc123") -> PushSubscription:
    return PushSubscription.objects.create(
        user=user, endpoint=endpoint, p256dh_key="fake-p256dh", auth_key="fake-auth"
    )


@pytest.mark.django_db
class TestWebPushServiceSinConfigurar:
    def test_no_hace_nada_sin_vapid_keys(self, customer, settings):
        settings.VAPID_PUBLIC_KEY = ""
        settings.VAPID_PRIVATE_KEY = ""
        _make_subscription(customer)

        with patch("pywebpush.webpush") as mock_webpush:
            WebPushService.send_to_user(customer, "Título", "Cuerpo")
            mock_webpush.assert_not_called()

    def test_is_configured_false_sin_llaves(self, settings):
        settings.VAPID_PUBLIC_KEY = ""
        settings.VAPID_PRIVATE_KEY = ""
        assert WebPushService.is_configured() is False


@pytest.mark.django_db
class TestWebPushServiceConfigurado:
    def test_envia_a_cada_suscripcion_del_usuario(self, customer, settings):
        settings.VAPID_PUBLIC_KEY = "fake-public"
        settings.VAPID_PRIVATE_KEY = "fake-private"
        _make_subscription(customer, endpoint="https://fcm.googleapis.com/fcm/send/one")
        _make_subscription(customer, endpoint="https://fcm.googleapis.com/fcm/send/two")

        with patch("pywebpush.webpush") as mock_webpush:
            WebPushService.send_to_user(customer, "Título", "Cuerpo")
            assert mock_webpush.call_count == 2

    def test_is_configured_true_con_llaves(self, settings):
        settings.VAPID_PUBLIC_KEY = "fake-public"
        settings.VAPID_PRIVATE_KEY = "fake-private"
        assert WebPushService.is_configured() is True

    def test_elimina_suscripcion_expirada_410(self, customer, settings):
        from pywebpush import WebPushException

        settings.VAPID_PUBLIC_KEY = "fake-public"
        settings.VAPID_PRIVATE_KEY = "fake-private"
        sub = _make_subscription(customer)

        response = MagicMock()
        response.status_code = 410
        with patch("pywebpush.webpush", side_effect=WebPushException("gone", response=response)):
            WebPushService.send_to_user(customer, "Título", "Cuerpo")

        assert not PushSubscription.objects.filter(pk=sub.pk).exists()

    def test_conserva_suscripcion_en_error_distinto_a_410(self, customer, settings):
        from pywebpush import WebPushException

        settings.VAPID_PUBLIC_KEY = "fake-public"
        settings.VAPID_PRIVATE_KEY = "fake-private"
        sub = _make_subscription(customer)

        response = MagicMock()
        response.status_code = 500
        with patch("pywebpush.webpush", side_effect=WebPushException("boom", response=response)):
            WebPushService.send_to_user(customer, "Título", "Cuerpo")

        assert PushSubscription.objects.filter(pk=sub.pk).exists()
