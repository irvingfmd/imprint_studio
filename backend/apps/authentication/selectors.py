"""
Selectores de la app authentication.

Queries de solo lectura para usuarios.
"""

from django.db.models import Q, QuerySet

from apps.authentication.models import User


def get_all_users(search: str | None = None, status: str | None = None) -> QuerySet:
    """status: "active", "inactive" (incluye eliminados) o None (todos los no eliminados)."""
    if status == "inactive":
        # Los eliminados siempre quedan con is_active=False, así que caen aquí.
        qs = User.objects.filter(is_active=False)
    elif status == "active":
        qs = User.objects.filter(is_active=True, is_deleted=False)
    else:
        qs = User.objects.filter(is_deleted=False)
    if search:
        qs = qs.filter(
            Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
            | Q(phone__icontains=search)
        )
    return qs.order_by("created_at")


def get_user_by_id(user_id: str) -> User | None:
    try:
        return User.objects.get(id=user_id, is_deleted=False)
    except User.DoesNotExist:
        return None
