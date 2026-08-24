from rest_framework.permissions import BasePermission, IsAuthenticated

from apps.households.models import Household


class IsHouseholdOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        if not request.user or not getattr(request.user, "is_authenticated", False):
            return False
        if hasattr(obj, "user_id"):
            return obj.user_id == request.user.id
        if hasattr(obj, "user"):
            return obj.user.id == request.user.id
        return False


class IsAuthenticatedCitizen(IsAuthenticated):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return bool(getattr(request.user, "is_authenticated", False))
