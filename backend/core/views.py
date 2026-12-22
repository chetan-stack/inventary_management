from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    AuditLog,
    BOMItem,
    Customer,
    Inspection,
    Inventory,
    JobMove,
    Material,
    OutsideProcessJob,
    Part,
    PurchaseOrder,
    Quote,
    Shipment,
    Supplier,
    SupplierOrder,
    WorkCenter,
    WorkOrder,
    _stage_distribution,
    work_order_passed_final_inspection,
)
from .permissions import (
    AdminOnlyPermission,
    CustomerPermission,
    InspectionPermission,
    InventoryPermission,
    JobMovePermission,
    MaterialPermission,
    OutsideProcessJobPermission,
    PartPermission,
    PurchaseOrderPermission,
    QuotePermission,
    ReceiptPermission,
    RolePermission,
    ShipmentPermission,
    SupplierOrderPermission,
    SupplierPermission,
    WorkCenterPermission,
    WorkOrderPermission,
)
from .serializers import (
    AuditLogSerializer,
    CustomerSerializer,
    InspectionSerializer,
    InventorySerializer,
    JobMoveSerializer,
    MaterialSerializer,
    MeSerializer,
    ConvertQuoteSerializer,
    OutsideProcessJobSerializer,
    PartSerializer,
    POReviewNoteSerializer,
    PurchaseOrderSerializer,
    QuoteSerializer,
    ReceiptSerializer,
    ShipmentSerializer,
    SupplierOrderSerializer,
    SupplierSerializer,
    WorkCenterSerializer,
    WorkOrderSerializer,
)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(MeSerializer(request.user).data)


class CompanyScopedMixin:
    def get_queryset(self):
        return super().get_queryset().filter(company=self.request.user.company)

    def perform_create(self, serializer):
        serializer.save(company=self.request.user.company)


class CustomerViewSet(CompanyScopedMixin, viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [IsAuthenticated, CustomerPermission]


class SupplierViewSet(CompanyScopedMixin, viewsets.ModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [IsAuthenticated, SupplierPermission]


class MaterialViewSet(CompanyScopedMixin, viewsets.ModelViewSet):
    queryset = Material.objects.all()
    serializer_class = MaterialSerializer
    permission_classes = [IsAuthenticated, MaterialPermission]


class PartViewSet(CompanyScopedMixin, viewsets.ModelViewSet):
    queryset = Part.objects.all()
    serializer_class = PartSerializer
    permission_classes = [IsAuthenticated, PartPermission]


class WorkCenterViewSet(CompanyScopedMixin, viewsets.ModelViewSet):
    queryset = WorkCenter.objects.all()
    serializer_class = WorkCenterSerializer
    permission_classes = [IsAuthenticated, WorkCenterPermission]


class PurchaseOrderViewSet(CompanyScopedMixin, viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.all().prefetch_related('lines', 'review_notes').select_related('customer')
    serializer_class = PurchaseOrderSerializer
    permission_classes = [IsAuthenticated, PurchaseOrderPermission]

    @action(detail=True, methods=['post'], url_path='review-notes')
    def add_review_note(self, request, pk=None):
        po = self.get_object()
        serializer = POReviewNoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(purchase_order=po)
        return Response(serializer.data, status=201)


class QuoteViewSet(CompanyScopedMixin, viewsets.ModelViewSet):
    queryset = Quote.objects.all().select_related('customer', 'converted_po')
    serializer_class = QuoteSerializer
    permission_classes = [IsAuthenticated, QuotePermission]

    @action(detail=True, methods=['post'], url_path='convert')
    def convert_to_po(self, request, pk=None):
        quote = self.get_object()
        if quote.status == 'converted':
            return Response({'detail': 'Quote already converted.'}, status=400)
        serializer = ConvertQuoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            po = PurchaseOrder.objects.create(
                company=quote.company,
                po_number=serializer.validated_data['po_number'],
                customer=quote.customer,
                po_date=timezone.now().date(),
                due_date=serializer.validated_data['due_date'],
                status='new',
            )
            quote.status = 'converted'
            quote.converted_po = po
            quote.save()
        return Response(PurchaseOrderSerializer(po).data, status=201)


class AuditLogViewSet(CompanyScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.all().order_by('-timestamp')
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, AdminOnlyPermission]


class InventoryViewSet(CompanyScopedMixin, viewsets.ModelViewSet):
    queryset = Inventory.objects.all()
    serializer_class = InventorySerializer
    permission_classes = [IsAuthenticated, InventoryPermission]


class SupplierOrderViewSet(CompanyScopedMixin, viewsets.ModelViewSet):
    queryset = SupplierOrder.objects.all().prefetch_related('receipts').select_related('supplier', 'inventory')
    serializer_class = SupplierOrderSerializer

    def get_permissions(self):
        if self.action == 'add_receipt':
            return [IsAuthenticated(), ReceiptPermission()]
        return [IsAuthenticated(), SupplierOrderPermission()]

    @action(detail=True, methods=['post'], url_path='receipts')
    def add_receipt(self, request, pk=None):
        supplier_order = self.get_object()
        serializer = ReceiptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            receipt = serializer.save(supplier_order=supplier_order, received_by=request.user)
            supplier_order.inventory.on_hand += receipt.qty_received
            supplier_order.inventory.save()
            total_received = supplier_order.receipts.aggregate(total=Sum('qty_received'))['total'] or Decimal('0')
            supplier_order.status = 'received' if total_received >= supplier_order.qty else 'in_transit'
            supplier_order.save()
        return Response(serializer.data, status=201)


def _on_order_for(inventory):
    """Remaining un-received qty across an Inventory row's open supplier orders."""
    total = sum(
        (so.qty - (so.receipts.aggregate(total=Sum('qty_received'))['total'] or Decimal('0')))
        for so in inventory.supplier_orders.exclude(status='received')
    )
    return total if isinstance(total, Decimal) else Decimal('0.000')


class InventoryCheckView(APIView):
    """Computed report (spec §5): required/short/status per BOM item across
    every PO of the user's company. Matches Inventory by BOMItem's identity
    (item_type, description, unit) since BOMItem has no Material FK."""
    permission_classes = [IsAuthenticated, RolePermission]

    def get(self, request):
        company = request.user.company
        bom_items = (
            BOMItem.objects
            .filter(
                item_type__in=('raw_material', 'purchased_component'),
                po_line__purchase_order__company=company,
            )
            .select_related('po_line', 'po_line__purchase_order')
        )
        inventory_by_key = {
            (inv.item_type, inv.description, inv.unit): inv
            for inv in Inventory.objects.filter(company=company)
        }

        rows = []
        po_counts = {}
        for bom_item in bom_items:
            po_line = bom_item.po_line
            po = po_line.purchase_order
            inv = inventory_by_key.get((bom_item.item_type, bom_item.description, bom_item.unit))
            on_hand = inv.on_hand if inv else Decimal('0')
            on_order = _on_order_for(inv) if inv else Decimal('0')
            required = po_line.qty * bom_item.qty_per_piece
            short = max(required - on_hand - on_order, Decimal('0'))
            if on_hand >= required:
                row_status = 'OK'
            elif on_hand + on_order >= required:
                row_status = 'ON ORDER'
            else:
                row_status = 'ORDER NOW'
            rows.append({
                'po_number': po.po_number,
                'drawing_no': po_line.drawing_no,
                'item_type': bom_item.item_type,
                'item': bom_item.description,
                'unit': bom_item.unit,
                'required': str(required),
                'on_hand': str(on_hand),
                'on_order': str(on_order),
                'short': str(short),
                'status': row_status,
            })
            counts = po_counts.setdefault(po.po_number, {'ok': 0, 'on_order': 0, 'order_now': 0})
            key = {'OK': 'ok', 'ON ORDER': 'on_order', 'ORDER NOW': 'order_now'}[row_status]
            counts[key] += 1

        summary = [
            {'po_number': po_number, 'ok': counts['ok'], 'on_order': counts['on_order'], 'order_now': counts['order_now']}
            for po_number, counts in po_counts.items()
        ]
        return Response({'summary': summary, 'rows': rows})


class WorkOrderViewSet(viewsets.ModelViewSet):
    queryset = (
        WorkOrder.objects.all()
        .select_related('po_line', 'po_line__purchase_order', 'work_center')
        .prefetch_related('moves', 'outside_process_jobs')
    )
    serializer_class = WorkOrderSerializer

    def get_queryset(self):
        return super().get_queryset().filter(po_line__purchase_order__company=self.request.user.company)

    def get_permissions(self):
        if self.action == 'add_move':
            return [IsAuthenticated(), JobMovePermission()]
        return [IsAuthenticated(), WorkOrderPermission()]

    @action(detail=True, methods=['post'], url_path='moves')
    def add_move(self, request, pk=None):
        work_order = self.get_object()
        serializer = JobMoveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from_stage = serializer.validated_data.get('from_stage')
        qty = serializer.validated_data['qty']
        if not from_stage:
            return Response({'detail': 'from_stage is required.'}, status=400)
        available = _stage_distribution(work_order).get(from_stage, 0)
        if available < qty:
            return Response(
                {'detail': f'Only {available} available at {from_stage}, cannot move {qty}.'}, status=400,
            )
        with transaction.atomic():
            move = serializer.save(work_order=work_order, operator=request.user)
        return Response(JobMoveSerializer(move).data, status=201)


class OutsideProcessJobViewSet(viewsets.ModelViewSet):
    queryset = OutsideProcessJob.objects.all().select_related('work_order', 'vendor')
    serializer_class = OutsideProcessJobSerializer
    permission_classes = [IsAuthenticated, OutsideProcessJobPermission]

    def get_queryset(self):
        return super().get_queryset().filter(work_order__po_line__purchase_order__company=self.request.user.company)


class InspectionViewSet(viewsets.ModelViewSet):
    queryset = Inspection.objects.all().select_related('work_order', 'inspected_by')
    serializer_class = InspectionSerializer
    permission_classes = [IsAuthenticated, InspectionPermission]

    def get_queryset(self):
        return super().get_queryset().filter(work_order__po_line__purchase_order__company=self.request.user.company)


class ShopFloorBoardView(APIView):
    """Computed board (spec §2): per-stage cards plus work-center load,
    derived from WorkOrder + JobMove, nothing stored directly."""
    permission_classes = [IsAuthenticated, RolePermission]

    def get(self, request):
        company = request.user.company
        work_orders = (
            WorkOrder.objects.filter(po_line__purchase_order__company=company)
            .select_related('po_line', 'po_line__purchase_order', 'work_center')
            .prefetch_related('po_line__routing_steps', 'moves')
        )

        stage_cards = {stage: [] for stage, _ in JobMove.STAGE_CHOICES}
        load_by_wc = {}

        for wo in work_orders:
            distribution = _stage_distribution(wo)
            po_line = wo.po_line
            po = po_line.purchase_order
            for stage, qty in distribution.items():
                if qty > 0:
                    stage_cards[stage].append({
                        'work_order_id': wo.id,
                        'po_number': po.po_number,
                        'drawing_no': po_line.drawing_no,
                        'qty': qty,
                        'work_center': wo.work_center.name if wo.work_center else None,
                        'due_date': wo.due_date,
                    })

            is_open = distribution['complete'] < po_line.qty
            if wo.work_center and is_open:
                entry = load_by_wc.setdefault(wo.work_center_id, {
                    'work_center': wo.work_center.name, 'open_jobs': 0, 'hours_left': Decimal('0'),
                })
                entry['open_jobs'] += 1
                remaining = distribution['machining'] + distribution['fabrication']
                if remaining:
                    entry['hours_left'] += sum(
                        (step.hours_per_piece * remaining)
                        for step in po_line.routing_steps.all()
                        if step.work_center_id == wo.work_center_id
                    )

        stages = [
            {'stage': stage, 'label': label, 'cards': stage_cards[stage]}
            for stage, label in JobMove.STAGE_CHOICES
        ]
        work_center_load = [
            {
                'work_center': entry['work_center'],
                'open_jobs': entry['open_jobs'],
                'hours_left': str(entry['hours_left'].quantize(Decimal('0.01'))),
                'status': 'Running' if entry['open_jobs'] > 0 else 'Idle',
            }
            for entry in load_by_wc.values()
        ]
        return Response({'stages': stages, 'work_center_load': work_center_load})


class ShipmentViewSet(viewsets.ModelViewSet):
    queryset = Shipment.objects.all().select_related(
        'work_order', 'work_order__po_line', 'work_order__po_line__purchase_order',
    )
    serializer_class = ShipmentSerializer
    permission_classes = [IsAuthenticated, ShipmentPermission]

    def get_queryset(self):
        return super().get_queryset().filter(work_order__po_line__purchase_order__company=self.request.user.company)


class DeliveryProgressView(APIView):
    """Computed report (spec §5): delivered / ready / in_shop / awaiting qty
    per PO, derived from WorkOrder stage distribution + Shipment, nothing
    stored directly. Out of scope for this milestone: packing-slip PDFs and
    the prototype's upcoming-dates/risk column (presentational extras, not
    core shipping logic)."""
    permission_classes = [IsAuthenticated, RolePermission]

    def get(self, request):
        company = request.user.company
        purchase_orders = PurchaseOrder.objects.filter(company=company).prefetch_related(
            'lines__work_orders__moves', 'lines__work_orders__shipments',
        )
        rows = []
        for po in purchase_orders:
            delivered = ready = in_shop = awaiting = 0
            for line in po.lines.all():
                for wo in line.work_orders.all():
                    distribution = _stage_distribution(wo)
                    shipments = list(wo.shipments.all())
                    shipped = sum(s.qty for s in shipments)
                    in_shop += distribution['machining'] + distribution['fabrication'] + distribution['inventory_ready']
                    ready += distribution['complete'] - shipped
                    awaiting += distribution['material_ordered']
                    delivered += sum(s.qty for s in shipments if s.status == 'delivered')
            rows.append({
                'po_number': po.po_number,
                'delivered': delivered,
                'ready': ready,
                'in_shop': in_shop,
                'awaiting': awaiting,
            })
        return Response({'rows': rows})
