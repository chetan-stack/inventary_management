from django.contrib.auth.models import AbstractUser
from django.core.serializers.json import DjangoJSONEncoder
from django.core.validators import MinValueValidator
from django.db import models


class Company(models.Model):
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    address = models.TextField(blank=True)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    currency = models.CharField(max_length=10, default='USD')
    timezone = models.CharField(max_length=50, default='UTC')
    po_number_prefix = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.name


class User(AbstractUser):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('sales', 'Sales'),
        ('engineer', 'Engineer'),
        ('purchase', 'Purchase'),
        ('store', 'Store'),
        ('planner', 'Planner'),
        ('operator', 'Operator'),
        ('quality', 'Quality'),
        ('dispatch', 'Dispatch'),
        ('accounts', 'Accounts'),
        ('customer', 'Customer'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='operator')
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    # Which Customer record a role='customer' portal login represents (null
    # for staff users). Different from `company`, which is the shop/tenant
    # the login belongs to either way.
    customer = models.ForeignKey('Customer', null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return self.username


class Customer(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    contact_name = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Supplier(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    contact_name = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Material(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    unit = models.CharField(max_length=20)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.code} - {self.name}'


class Part(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    drawing_no = models.CharField(max_length=100)
    rev = models.CharField(max_length=20, blank=True)
    description = models.CharField(max_length=255, blank=True)
    material = models.ForeignKey(Material, null=True, blank=True, on_delete=models.SET_NULL)
    unit = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.drawing_no} rev {self.rev}'


class WorkCenter(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.code} - {self.name}'


class PurchaseOrder(models.Model):
    STATUS_CHOICES = [
        ('new', 'New'),
        ('po_received', 'PO Received'),
        ('drawings_loaded', 'Drawings Loaded'),
        ('inventory_checked', 'Inventory Checked'),
        ('material_ordered', 'Material Ordered'),
        ('in_production', 'In Production'),
        ('delivered', 'Delivered'),
    ]
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    po_number = models.CharField(max_length=100, unique=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='purchase_orders')
    po_date = models.DateField()
    due_date = models.DateField()
    partial_shipments = models.BooleanField(default=False)
    cert_required = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.po_number


class Quote(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('converted', 'Converted to PO'),
    ]
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    quote_no = models.CharField(max_length=100, unique=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT)
    part_description = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    converted_po = models.ForeignKey(PurchaseOrder, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.quote_no


class POLine(models.Model):
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name='lines')
    line_no = models.PositiveIntegerField()
    drawing_no = models.CharField(max_length=100)
    rev = models.CharField(max_length=20, blank=True)
    description = models.CharField(max_length=255, blank=True)
    qty = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    material = models.ForeignKey(Material, null=True, blank=True, on_delete=models.SET_NULL)
    qty_per_piece = models.DecimalField(max_digits=10, decimal_places=3, default=0)

    class Meta:
        ordering = ['line_no']

    def __str__(self):
        return f'{self.purchase_order.po_number} line {self.line_no}'


class BOMItem(models.Model):
    ITEM_TYPE_CHOICES = [
        ('raw_material', 'Raw Material'),
        ('purchased_component', 'Purchased Component'),
        ('outside_process', 'Outside Process'),
    ]
    po_line = models.ForeignKey(POLine, on_delete=models.CASCADE, related_name='bom_items')
    item_no = models.PositiveIntegerField()
    item_type = models.CharField(max_length=20, choices=ITEM_TYPE_CHOICES)
    description = models.CharField(max_length=255)
    qty_per_piece = models.DecimalField(max_digits=10, decimal_places=3)
    unit = models.CharField(max_length=20)

    class Meta:
        ordering = ['item_no']

    def __str__(self):
        return f'{self.po_line} bom item {self.item_no}'


class Inventory(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    item_type = models.CharField(max_length=20, choices=BOMItem.ITEM_TYPE_CHOICES)
    description = models.CharField(max_length=255)
    unit = models.CharField(max_length=20)
    on_hand = models.DecimalField(max_digits=12, decimal_places=3, default=0)

    class Meta:
        unique_together = ('company', 'item_type', 'description', 'unit')
        verbose_name_plural = 'Inventory'

    def __str__(self):
        return f'{self.description} ({self.on_hand} {self.unit})'


class RoutingStep(models.Model):
    po_line = models.ForeignKey(POLine, on_delete=models.CASCADE, related_name='routing_steps')
    step_no = models.PositiveIntegerField()
    work_center = models.ForeignKey(WorkCenter, on_delete=models.PROTECT)
    operation = models.CharField(max_length=255)
    hours_per_piece = models.DecimalField(max_digits=6, decimal_places=2)

    class Meta:
        ordering = ['step_no']

    def __str__(self):
        return f'{self.po_line} step {self.step_no}'


class POReviewNote(models.Model):
    STATUS_CHOICES = [('pending', 'Pending'), ('ok', 'OK')]
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name='review_notes')
    # ponytail: spec calls this field `check`, but Model.check() is a reserved
    # classmethod Django's system-check framework calls on every model class
    # (raises E020 if shadowed) — named `check_item` instead, same meaning.
    check_item = models.CharField(max_length=255)
    result = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'{self.purchase_order.po_number} note: {self.check_item}'


class SupplierOrder(models.Model):
    STATUS_CHOICES = [('ordered', 'Ordered'), ('in_transit', 'In Transit'), ('received', 'Received')]
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    order_no = models.CharField(max_length=100, unique=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT)
    inventory = models.ForeignKey(Inventory, on_delete=models.PROTECT, related_name='supplier_orders')
    qty = models.DecimalField(max_digits=12, decimal_places=3)
    linked_po = models.ForeignKey(PurchaseOrder, null=True, blank=True, on_delete=models.SET_NULL)
    linked_drawing_no = models.CharField(max_length=100, blank=True)
    order_date = models.DateField()
    eta = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ordered')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.order_no


class Receipt(models.Model):
    # ponytail: no per-lot StockMovement ledger — Inventory.on_hand stays a
    # simple aggregate, Receipt just records heat/lot/bin/cert for audit at
    # receiving time. Upgrade to a lot-level stock table in a future
    # milestone if per-lot stock splitting is needed.
    supplier_order = models.ForeignKey(SupplierOrder, on_delete=models.CASCADE, related_name='receipts')
    qty_received = models.DecimalField(max_digits=12, decimal_places=3)
    heat_lot_no = models.CharField(max_length=100, blank=True)
    storage_bin = models.CharField(max_length=50, blank=True)
    cert_attached = models.BooleanField(default=False)
    received_at = models.DateTimeField(auto_now_add=True)
    received_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f'{self.supplier_order.order_no} receipt {self.qty_received}'


class WorkOrder(models.Model):
    PRIORITY_CHOICES = [('low', 'Low'), ('normal', 'Normal'), ('high', 'High')]
    po_line = models.ForeignKey(POLine, on_delete=models.CASCADE, related_name='work_orders')
    due_date = models.DateField()
    work_center = models.ForeignKey(WorkCenter, null=True, blank=True, on_delete=models.SET_NULL)
    scheduled_date = models.DateField(null=True, blank=True)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='normal')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'WO for {self.po_line}'


class JobMove(models.Model):
    # ponytail: append-only ledger, same philosophy as Receipt — current
    # stage is never stored, it's computed by replaying moves
    # (see views._stage_distribution).
    STAGE_CHOICES = [
        ('material_ordered', 'Material Ordered'),
        ('inventory_ready', 'Inventory (Ready)'),
        ('machining', 'Machining'),
        ('fabrication', 'Fabrication'),
        ('complete', 'Complete (To Deliver)'),
    ]
    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, related_name='moves')
    from_stage = models.CharField(max_length=20, choices=STAGE_CHOICES, null=True, blank=True)
    to_stage = models.CharField(max_length=20, choices=STAGE_CHOICES)
    qty = models.PositiveIntegerField()
    work_center = models.ForeignKey(WorkCenter, null=True, blank=True, on_delete=models.SET_NULL)
    operator = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    moved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['moved_at']

    def __str__(self):
        return f'{self.work_order} {self.from_stage} -> {self.to_stage} ({self.qty})'


def _stage_distribution(work_order):
    """Current qty at each of the 5 shop-floor stages for a work order,
    computed by replaying its JobMove ledger (never stored directly).
    Lives here (not in views.py) so both views.py and serializers.py
    (ShipmentSerializer's ready-qty check) can import it without a
    serializers <-> views circular import."""
    distribution = {stage: 0 for stage, _ in JobMove.STAGE_CHOICES}
    distribution['material_ordered'] = work_order.po_line.qty
    for move in work_order.moves.order_by('moved_at'):
        distribution[move.from_stage] -= move.qty
        distribution[move.to_stage] += move.qty
    return distribution


class OutsideProcessJob(models.Model):
    STATUS_CHOICES = [('pending', 'Pending'), ('returned', 'Returned')]
    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, related_name='outside_process_jobs')
    vendor = models.ForeignKey(Supplier, on_delete=models.PROTECT)
    process = models.CharField(max_length=255)
    sent_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    def __str__(self):
        return f'{self.work_order} -> {self.vendor} ({self.process})'


class Inspection(models.Model):
    TYPE_CHOICES = [
        ('first_article', 'First Article'),
        ('in_process', 'In-Process'),
        ('final', 'Final'),
    ]
    RESULT_CHOICES = [
        ('pending', 'Pending'),
        ('passed', 'Passed'),
        ('rework', 'Rework'),
        ('scrap', 'Scrap'),
    ]
    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, related_name='inspections')
    inspection_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    qty = models.PositiveIntegerField()
    measured_value = models.CharField(max_length=255, blank=True)
    result = models.CharField(max_length=20, choices=RESULT_CHOICES, default='pending')
    inspected_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    inspected_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.work_order} {self.inspection_type} ({self.result})'


def work_order_passed_final_inspection(work_order):
    """True if `work_order` has at least one 'final'-type inspection with result='passed'
    covering its full po_line qty. This is the hook shipping (ShipmentSerializer) calls to
    enforce spec §5's "parts cannot ship until final inspection passes" rule."""
    return work_order.inspections.filter(inspection_type='final', result='passed', qty__gte=work_order.po_line.qty).exists()


class Shipment(models.Model):
    STATUS_CHOICES = [
        ('ready_to_ship', 'Ready to Ship'),
        ('in_transit', 'In Transit'),
        ('delivered', 'Delivered'),
    ]
    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, related_name='shipments')
    shipment_no = models.CharField(max_length=100, unique=True)
    qty = models.PositiveIntegerField()
    carrier = models.CharField(max_length=255, blank=True)
    ship_date = models.DateField(null=True, blank=True)
    eta = models.DateField(null=True, blank=True)
    delivered_date = models.DateField(null=True, blank=True)
    packing_slip = models.BooleanField(default=False)
    cert_of_conformance = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ready_to_ship')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.shipment_no


class Invoice(models.Model):
    STATUS_CHOICES = [('pending', 'Pending'), ('paid', 'Paid')]
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    invoice_no = models.CharField(max_length=100, unique=True)
    shipment = models.ForeignKey(Shipment, on_delete=models.PROTECT, related_name='invoices')
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.invoice_no


class Payment(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    paid_at = models.DateField()
    method = models.CharField(max_length=100, blank=True)
    recorded_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.invoice.invoice_no} payment {self.amount}'


class Return(models.Model):
    STATUS_CHOICES = [('pending', 'Pending'), ('resolved', 'Resolved')]
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.PROTECT)
    qty = models.PositiveIntegerField()
    problem = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Return of {self.qty} on {self.purchase_order.po_number}'


class Notification(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(max_length=255)
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username}: {self.message}'


class Message(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='messages')
    purchase_order = models.ForeignKey(PurchaseOrder, null=True, blank=True, on_delete=models.SET_NULL)
    subject = models.CharField(max_length=255)
    body = models.TextField()
    from_customer = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'{self.customer.name}: {self.subject}'


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('created', 'Created'),
        ('updated', 'Updated'),
        ('deleted', 'Deleted'),
    ]
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=50)
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    # ponytail: model_to_dict() can include date/datetime/Decimal values that
    # plain json can't serialize; DjangoJSONEncoder covers those.
    changes = models.JSONField(blank=True, null=True, encoder=DjangoJSONEncoder)
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.action} {self.model_name}#{self.object_id}'
