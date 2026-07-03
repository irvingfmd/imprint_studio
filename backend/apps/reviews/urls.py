"""
URLs de reseñas para clientes.
Se incluyen bajo /api/v1/orders/{order_id}/ desde orders/urls.py.
"""

from django.urls import path

from .views import OrderReviewView

urlpatterns = [
    path("", OrderReviewView.as_view(), name="order-review"),
]
