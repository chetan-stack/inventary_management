from django.db import transaction
from django.db.models import Sum
from rest_framework import serializers

from .models import (
    AuditLog,
    BOMItem,
    Company,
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
    _stage_distribution,
    work_order_passed_final_inspection,
)


class MeSerializer(serializers.ModelSerializer):
    role_display = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'role', 'role_display']

    def get_role_display(self, obj):
        return obj.get_role_display()


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = '__all__'
        read_only_fields = ['company']


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = '__all__'
        read_only_fields = ['company']


class MaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Material
        fields = '__all__'
        read_only_fields = ['company']


class PartSerializer(serializers.ModelSerializer):
    class Meta:
        model = Part
        fields = '__all__'
        read_only_fields = ['company']


class WorkCenterSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkCenter
        fields = '__all__'
        read_only_fields = ['company']


class BOMItemSerializer(serializers.ModelSerializer):
    item_no = serializers.IntegerField(required=False)

    class Meta:
        model = BOMItem
        fields = ['id', 'item_no', 'item_type', 'description', 'qty_per_piece', 'unit']


class RoutingStepSerializer(serializers.ModelSerializer):
    step_no = serializers.IntegerField(required=False)

    class Meta:
        model = RoutingStep
        fields = ['id', 'step_no', 'work_center', 'operation', 'hours_per_piece']


class POReviewNoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = POReviewNote
        fields = ['id', 'check_item', 'result', 'status', 'created_at']


class POLineSerializer(serializers.ModelSerializer):
    line_no = serializers.IntegerField(required=False)
    bom_items = BOMItemSerializer(many=True, required=False)
    routing_steps = RoutingStepSerializer(many=True, required=False)

    class Meta:
        model = POLine
        fields = [
            'id', 'line_no', 'drawing_no', 'rev', 'description', 'qty',
            'material', 'qty_per_piece', 'bom_items', 'routing_steps',
        ]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    lines = POLineSerializer(many=True)
    review_notes = POReviewNoteSerializer(many=True, read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = '__all__'
        read_only_fields = ['company']

    def _create_lines(self, purchase_order, lines_data):
        for i, line_data in enumerate(lines_data, start=1):
            bom_items_data = line_data.pop('bom_items', [])
            routing_steps_data = line_data.pop('routing_steps', [])
            line = POLine.objects.create(purchase_order=purchase_order, line_no=i, **line_data)
            for item_data in bom_items_data:
                item_data.pop('item_no', None)
            for step_data in routing_steps_data:
                step_data.pop('step_no', None)
            BOMItem.objects.bulk_create(
                BOMItem(po_line=line, item_no=j, **item_data)
                for j, item_data in enumerate(bom_items_data, start=1)
            )
            RoutingStep.objects.bulk_create(
                RoutingStep(po_line=line, step_no=j, **step_data)
                for j, step_data in enumerate(routing_steps_data, start=1)
            )

    @transaction.atomic
    def create(self, validated_data):
        lines_data = validated_data.pop('lines')
        for line_data in lines_data:
            line_data.pop('line_no', None)
        purchase_order = PurchaseOrder.objects.create(**validated_data)
        self._create_lines(purchase_order, lines_data)
        return purchase_order

    @transaction.atomic
    def update(self, instance, validated_data):
        lines_data = validated_data.pop('lines', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if lines_data is not None:
            for line_data in lines_data:
                line_data.pop('line_no', None)
            instance.lines.all().delete()
            self._create_lines(instance, lines_data)
        return instance


class QuoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Quote
        fields = '__all__'
        read_only_fields = ['company', 'status', 'converted_po']


class ConvertQuoteSerializer(serializers.Serializer):
    po_number = serializers.CharField()
    due_date = serializers.DateField()


class SubmitPortalOrderSerializer(serializers.Serializer):
    """Customer-submitted PO request via the portal — a PO header only
    (no lines yet, same reasoning as ConvertQuoteSerializer's PO-from-quote:
    staff fills in drawings/BOM through the normal PO editing flow)."""
    po_number = serializers.CharField()
    due_date = serializers.DateField()
    notes = serializers.CharField(required=False, allow_blank=True, default='')


class RequestPortalQuoteSerializer(serializers.Serializer):
    """Customer-submitted quote request via the portal — price is Sales'
    to fill in after review, so it's not collected here."""
    part_description = serializers.CharField()
    quantity = serializers.IntegerField(min_value=1)


class InventorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Inventory
        fields = '__all__'
        read_only_fields = ['company']


class ReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = Receipt
        fields = ['id', 'qty_received', 'heat_lot_no', 'storage_bin', 'cert_attached', 'received_at', 'received_by']
        read_only_fields = ['received_at', 'received_by']


class SupplierOrderSerializer(serializers.ModelSerializer):
    receipts = ReceiptSerializer(many=True, read_only=True)

    class Meta:
        model = SupplierOrder
        fields = '__all__'
        read_only_fields = ['company']


class JobMoveSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobMove
        fields = ['id', 'from_stage', 'to_stage', 'qty', 'work_center', 'operator', 'moved_at']


class OutsideProcessJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = OutsideProcessJob
        fields = '__all__'


class WorkOrderSerializer(serializers.ModelSerializer):
    moves = JobMoveSerializer(many=True, read_only=True)
    outside_process_jobs = OutsideProcessJobSerializer(many=True, read_only=True)

    class Meta:
        model = WorkOrder
        fields = '__all__'


class InspectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Inspection
        fields = '__all__'


class ShipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shipment
        fields = '__all__'

    def validate(self, attrs):
        # Only enforce the two shipping rules (spec §5) on create — qty vs.
        # ready-available is a point-in-time check at creation, not something
        # that should retroactively invalidate an existing shipment on PATCH.
        if self.instance is None:
            work_order = attrs['work_order']
            if not work_order_passed_final_inspection(work_order):
                raise serializers.ValidationError('Parts cannot ship until final inspection passes.')
            already_shipped = Shipment.objects.filter(work_order=work_order).aggregate(total=Sum('qty'))['total'] or 0
            ready_available = _stage_distribution(work_order)['complete'] - already_shipped
            if attrs['qty'] > ready_available:
                raise serializers.ValidationError('Shipment qty cannot exceed ready qty.')
        return attrs


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id', 'amount', 'paid_at', 'method', 'recorded_by', 'created_at']
        read_only_fields = ['recorded_by']


class InvoiceSerializer(serializers.ModelSerializer):
    payments = PaymentSerializer(many=True, read_only=True)

    class Meta:
        model = Invoice
        fields = '__all__'
        read_only_fields = ['company', 'customer', 'status']

    def create(self, validated_data):
        # customer is derived server-side from the shipment's chain, never
        # taken from the client (it's read-only above) — see milestone spec.
        shipment = validated_data['shipment']
        validated_data['customer'] = shipment.work_order.po_line.purchase_order.customer
        return super().create(validated_data)


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = '__all__'


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ['id', 'name', 'address', 'tax_rate', 'currency', 'timezone', 'po_number_prefix']


class ReturnSerializer(serializers.ModelSerializer):
    class Meta:
        model = Return
        fields = '__all__'
        read_only_fields = ['company']


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = '__all__'
        read_only_fields = ['company', 'user', 'message', 'link', 'created_at']


# --- Customer portal serializers ---

class PortalPOLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = POLine
        fields = ['drawing_no', 'rev', 'description', 'qty']


class PortalPurchaseOrderSerializer(serializers.ModelSerializer):
    """Stripped-down PO view for the customer portal — excludes internal
    notes/review_notes and BOM/routing shop-floor detail (spec: customers
    must not see internal production detail)."""
    lines = PortalPOLineSerializer(many=True, read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = ['id', 'po_number', 'po_date', 'due_date', 'status', 'lines']


class PortalShipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shipment
        fields = ['id', 'shipment_no', 'qty', 'carrier', 'ship_date', 'eta', 'delivered_date', 'status']


class MessageSerializer(serializers.ModelSerializer):
    """Portal-side default: company/customer/from_customer are all
    server-derived (MyMessagesViewSet.perform_create forces them), so a
    customer can only ever send a message as themselves."""
    class Meta:
        model = Message
        fields = '__all__'
        read_only_fields = ['company', 'customer', 'from_customer']


class InternalMessageSerializer(MessageSerializer):
    """Staff side (/api/messages/): only company is forced server-side —
    sales sets customer/purchase_order/from_customer directly (e.g. to
    reply with from_customer=False)."""
    class Meta(MessageSerializer.Meta):
        read_only_fields = ['company']
