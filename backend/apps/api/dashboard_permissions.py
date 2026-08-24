from rest_framework.permissions import BasePermission

from apps.accounts.models import UserRole


class IsDashboardAdministrator(BasePermission):
    """Keep administrative reads separate from the mobile owner-scoped API."""

    message = "Administrator access is required for dashboard data."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == UserRole.ADMIN)
