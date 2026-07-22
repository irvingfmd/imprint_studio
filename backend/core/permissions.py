"""
Permisos base del sistema.

Documentados en 04-api-specification.md.
"""

from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    """
    Permite acceso únicamente a usuarios con rol ADMIN.
    """

    message = "Permission denied"

    def has_permission(self, request, view) -> bool:
        return request.user.is_authenticated and request.user.is_admin


class IsCustomer(BasePermission):
    """
    Permite acceso únicamente a usuarios con rol CUSTOMER.
    """

    message = "Permission denied"

    def has_permission(self, request, view) -> bool:
        return request.user.is_authenticated and request.user.is_customer


def is_owner_or_admin(request, obj) -> bool:
    """
    True si el usuario de la petición es admin o el dueño de `obj`.

    `obj` puede ser el propio recurso con campo `customer`/`user`, o
    exponer el pedido dueño a través de `.order` (ej. Payment, Quote,
    Shipment) — cubre el mismo chequeo que antes se copiaba a mano en
    cada vista (con el riesgo de que una copia se desincronice, ej. usando
    `user` donde debía ser `customer`).
    """
    if request.user.is_admin:
        return True

    owner = getattr(obj, "customer", None) or getattr(obj, "user", None)
    if owner is None and hasattr(obj, "order"):
        owner = getattr(obj.order, "customer", None)
    return owner == request.user


class IsOwnerOrAdmin(BasePermission):
    """
    Permite acceso al propietario del recurso o a un administrador.
    El objeto debe tener un campo customer/user, o un campo order cuyo
    pedido tenga el campo customer.
    """

    message = "Permission denied"

    def has_object_permission(self, request, view, obj) -> bool:
        return is_owner_or_admin(request, obj)
