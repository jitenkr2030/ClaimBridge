"""Custom DRF permissions — role-based + tenant-scoped."""
from rest_framework.permissions import BasePermission, SAFE_METHODS
from .models import Role, STAFF_ROLES, INTERNAL_ROLES


class IsAuthenticated(BasePermission):
    """User must be authenticated."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)


class IsCustomer(IsAuthenticated):
    """Only Customer role."""
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role == Role.CUSTOMER


class IsStaff(IsAuthenticated):
    """Any internal staff role (case manager, branch manager, etc.)."""
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role in STAFF_ROLES


class IsSuperAdmin(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role == Role.SUPER_ADMIN


class IsBranchManagerOrAbove(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role in {
            Role.SUPER_ADMIN, Role.BRANCH_MANAGER,
        }


class IsAdvocate(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role == Role.ADVOCATE


class IsPartner(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role == Role.PARTNER


class ReadOnly(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.method in SAFE_METHODS


class TenantScoped(IsAuthenticated):
    """
    Base for object-level tenant checks. Combine with IsStaff / IsCustomer.
    Object must expose `tenant` attribute (FK to tenants.Tenant).
    """
    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role == Role.SUPER_ADMIN:
            return True
        if not getattr(obj, 'tenant_id', None):
            return False
        return obj.tenant_id == user.tenant_id


class IsOwnerOrStaff(TenantScoped):
    """Customer can read/write own records; staff can access same-tenant records."""
    def has_object_permission(self, request, view, obj):
        if request.user.role in STAFF_ROLES:
            return super().has_object_permission(request, view, obj)
        # Customer: must own the object
        owner_field = getattr(view, 'owner_field', 'customer')
        owner = getattr(obj, owner_field, None)
        if owner is None:
            return False
        user_customer = getattr(request.user, 'customer_profile', None)
        if user_customer is None:
            return False
        return owner_id_match(owner, user_customer)


def owner_id_match(owner, user_customer) -> bool:
    """Match owner field which may be a Customer, User, or related object."""
    if owner == user_customer:
        return True
    if hasattr(owner, 'customer_id') and owner.customer_id == user_customer.id:
        return True
    if hasattr(owner, 'user_id') and owner.user_id == user_customer.user_id:
        return True
    if hasattr(owner, 'id') and owner.id == user_customer.id:
        return True
    return False
