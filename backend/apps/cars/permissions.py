from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.accounts.permissions import IsStaffOrAdmin


class PublicReadStaffWrite(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return IsStaffOrAdmin().has_permission(request, view)
