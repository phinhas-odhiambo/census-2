from rest_framework.permissions import BasePermission, IsAuthenticated

from .models import UserRole


class IsOwnerOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        return obj.id == request.user.id or request.user.role == UserRole.ADMIN


class IsAuthenticatedCitizenOrAdmin(IsAuthenticated):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.user.role in {UserRole.CITIZEN, UserRole.ADMIN}
