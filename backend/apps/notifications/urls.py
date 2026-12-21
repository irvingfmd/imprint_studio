"""
URLs de la app notifications.
"""

from django.urls import path

from .views import PushSubscriptionView, VapidPublicKeyView

urlpatterns = [
    # GET /api/v1/notifications/vapid-public-key/
    path("vapid-public-key/", VapidPublicKeyView.as_view(), name="vapid-public-key"),
    # POST/DELETE /api/v1/notifications/push-subscriptions/
    path("push-subscriptions/", PushSubscriptionView.as_view(), name="push-subscriptions"),
]
