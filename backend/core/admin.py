from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    AuditLog,
    BOMItem,
    Customer,
    Inspection,
    Inventory,
    Invoice,
    JobMove,
    Material,
    Message,
    Notification,
    OutsideProcessJob,
    Payment,
    POLine,
    POReviewNote,
    Part,
    PurchaseOrder,
    Quote,
    Receipt,
    Return,
    RoutingStep,
    Shipment,
    Supplier,
    SupplierOrder,
    User,
    WorkCenter,
    WorkOrder,
)


@admin.register(User)
class CoreUserAdmin(UserAdmin):
    list_display = UserAdmin.list_display + ('role',)
    list_filter = UserAdmin.list_filter + ('role',)
    fieldsets = UserAdmin.fieldsets + (
        ('Role', {'fields': ('role',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Role', {'fields': ('role',)}),
    )


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact_name', 'email', 'phone', 'is_active')
    search_fields = ('name', 'contact_name', 'email')


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact_name', 'email', 'phone', 'is_active')
    search_fields = ('name', 'contact_name', 'email')


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'unit', 'is_active')
    search_fields = ('code', 'name')


@admin.register(Part)
class PartAdmin(admin.ModelAdmin):
    list_display = ('drawing_no', 'rev', 'description', 'material', 'unit', 'is_active')
    search_fields = ('drawing_no', 'description')


@admin.register(WorkCenter)
class WorkCenterAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'is_active')
    search_fields = ('code', 'name')


class POLineInline(admin.TabularInline):
    model = POLine
    extra = 1


class BOMItemInline(admin.TabularInline):
    model = BOMItem
    extra = 0


class RoutingStepInline(admin.TabularInline):
    model = RoutingStep
    extra = 0


@admin.register(POLine)
class POLineAdmin(admin.ModelAdmin):
    list_display = ('purchase_order', 'line_no', 'drawing_no', 'qty', 'material')
    inlines = [BOMItemInline, RoutingStepInline]


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ('po_number', 'customer', 'po_date', 'due_date', 'status')
    search_fields = ('po_number',)
    inlines = [POLineInline]


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ('quote_no', 'customer', 'quantity', 'price', 'status')
    search_fields = ('quote_no',)


@admin.register(POReviewNote)
class POReviewNoteAdmin(admin.ModelAdmin):
    list_display = ('purchase_order', 'check_item', 'status', 'created_at')


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ('description', 'item_type', 'unit', 'on_hand', 'company')
    search_fields = ('description',)


class ReceiptInline(admin.TabularInline):
    model = Receipt
    extra = 0


@admin.register(SupplierOrder)
class SupplierOrderAdmin(admin.ModelAdmin):
    list_display = ('order_no', 'supplier', 'inventory', 'qty', 'status', 'order_date', 'eta')
    search_fields = ('order_no',)
    inlines = [ReceiptInline]


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = ('supplier_order', 'qty_received', 'heat_lot_no', 'storage_bin', 'cert_attached', 'received_at')


class JobMoveInline(admin.TabularInline):
    model = JobMove
    extra = 0


class OutsideProcessJobInline(admin.TabularInline):
    model = OutsideProcessJob
    extra = 0


@admin.register(WorkOrder)
class WorkOrderAdmin(admin.ModelAdmin):
    list_display = ('po_line', 'due_date', 'work_center', 'scheduled_date', 'priority')
    inlines = [JobMoveInline, OutsideProcessJobInline]


@admin.register(Inspection)
class InspectionAdmin(admin.ModelAdmin):
    list_display = ('work_order', 'inspection_type', 'qty', 'result', 'inspected_at')


@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ('shipment_no', 'work_order', 'qty', 'status', 'carrier', 'ship_date', 'eta', 'delivered_date')
    search_fields = ('shipment_no',)
    list_filter = ('status',)


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_no', 'shipment', 'customer', 'amount', 'due_date', 'status')
    search_fields = ('invoice_no',)
    list_filter = ('status',)
    inlines = [PaymentInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('invoice', 'amount', 'paid_at', 'method', 'recorded_by')


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('customer', 'subject', 'from_customer', 'purchase_order', 'created_at')
    list_filter = ('from_customer',)
    search_fields = ('subject', 'body')


@admin.register(Return)
class ReturnAdmin(admin.ModelAdmin):
    list_display = ('purchase_order', 'qty', 'status', 'created_at')
    list_filter = ('status',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'message', 'is_read', 'created_at')
    list_filter = ('is_read',)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('model_name', 'object_id', 'action', 'user', 'timestamp')
    list_filter = ('action', 'model_name')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
