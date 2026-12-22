from rest_framework.permissions import BasePermission, SAFE_METHODS


class RolePermission(BasePermission):
    """Base: admin role has full access; `customer` role is denied entirely
    (no per-record scoping exists yet); everyone else gets read access, and
    write access only if their role is in `write_roles`."""
    write_roles = ()

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if user.role == 'customer':
            return False
        if user.role == 'admin':
            return True
        if request.method in SAFE_METHODS:
            return True
        return user.role in self.write_roles


class AdminOnlyPermission(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role == 'admin')


class CustomerPermission(RolePermission):
    write_roles = ('sales',)


class SupplierPermission(RolePermission):
    write_roles = ('purchase',)


class MaterialPermission(RolePermission):
    write_roles = ()


class PartPermission(RolePermission):
    write_roles = ('engineer',)


class WorkCenterPermission(RolePermission):
    write_roles = ()


class PurchaseOrderPermission(RolePermission):
    write_roles = ('sales', 'engineer')


class QuotePermission(RolePermission):
    write_roles = ('sales',)


class InventoryPermission(RolePermission):
    write_roles = ('store',)


class SupplierOrderPermission(RolePermission):
    write_roles = ('purchase',)


class ReceiptPermission(RolePermission):
    write_roles = ('store',)


class WorkOrderPermission(RolePermission):
    write_roles = ('planner',)


class JobMovePermission(RolePermission):
    write_roles = ('operator', 'planner')


class OutsideProcessJobPermission(RolePermission):
    write_roles = ('planner',)


class InspectionPermission(RolePermission):
    write_roles = ('quality',)


class ShipmentPermission(RolePermission):
    write_roles = ('dispatch',)


class InvoicePermission(RolePermission):
    write_roles = ('accounts',)


class MessagePermission(RolePermission):
    write_roles = ('sales',)


class CompanySettingsPermission(RolePermission):
    write_roles = ()


class ReturnPermission(RolePermission):
    write_roles = ('quality', 'sales')


class CustomerPortalPermission(BasePermission):
    """Portal endpoints: only a customer-portal login (role='customer' with a
    linked Customer record) may use these. Read-only except the two explicit
    accept/reject quote actions and creating a new message."""
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role == 'customer' and user.customer_id)
