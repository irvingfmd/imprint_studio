"""
URLs administrativas de la app authentication.

Documentadas en 04-api-specification.md bajo /api/v1/admin/users/
"""

from django.urls import path

from apps.authentication.views import (
    AdminBulkDeleteUsersView,
    AdminCustomerPaymentHistoryView,
    AdminListUsersView,
    AdminReactivateUserView,
    AdminRetrieveUserView,
    AdminUpdateUserRoleView,
)

urlpatterns = [
    # GET/POST  /api/v1/admin/users/
    path("", AdminListUsersView.as_view(), name="admin-user-list"),
    # POST  /api/v1/admin/users/bulk-delete/
    path("bulk-delete/", AdminBulkDeleteUsersView.as_view(), name="admin-user-bulk-delete"),
    # GET/DELETE  /api/v1/admin/users/{user_id}/
    path("<uuid:user_id>/", AdminRetrieveUserView.as_view(), name="admin-user-detail"),
    # PUT  /api/v1/admin/users/{user_id}/role/
    path("<uuid:user_id>/role/", AdminUpdateUserRoleView.as_view(), name="admin-user-role"),
    # PUT  /api/v1/admin/users/{user_id}/reactivate/
    path("<uuid:user_id>/reactivate/", AdminReactivateUserView.as_view(), name="admin-user-reactivate"),
    # GET  /api/v1/admin/users/{user_id}/payments/
    path("<uuid:user_id>/payments/", AdminCustomerPaymentHistoryView.as_view(), name="admin-user-payments"),
]
