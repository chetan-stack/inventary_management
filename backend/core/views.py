import re
import uuid
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from pypdf import PdfReader
from pypdf.errors import PyPdfError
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
    Invoice,
    JobMove,
    Material,
    Message,
    Notification,
    OutsideProcessJob,
    Part,
    PurchaseOrder,
    Quote,
    Return,
    Shipment,
    Supplier,
    SupplierOrder,
    User,
    WorkCenter,
    WorkOrder,
    _stage_distribution,
    work_order_passed_final_inspection,
)
from .permissions import (
    AdminOnlyPermission,
    CompanySettingsPermission,
    CustomerPermission,
    CustomerPortalPermission,
    InspectionPermission,
    InventoryPermission,
    InvoicePermission,
    JobMovePermission,
    MaterialPermission,
    MessagePermission,
    OutsideProcessJobPermission,
    PartPermission,
    PurchaseOrderPermission,
    QuotePermission,
    ReceiptPermission,
    ReturnPermission,
    RolePermission,
    ShipmentPermission,
    SupplierOrderPermission,
    SupplierPermission,
    WorkCenterPermission,
    WorkOrderPermission,
)
from .serializers import (
    AuditLogSerializer,
    CompanySerializer,
    CustomerSerializer,
    InspectionSerializer,
    InternalMessageSerializer,
    InventorySerializer,
    InvoiceSerializer,
    JobMoveSerializer,
    MaterialSerializer,
    MessageSerializer,
    MeSerializer,
    ConvertQuoteSerializer,
    NotificationSerializer,
    OutsideProcessJobSerializer,
    PartSerializer,
    PaymentSerializer,
    POReviewNoteSerializer,
    PortalPurchaseOrderSerializer,
    PortalShipmentSerializer,
    PurchaseOrderSerializer,
    QuoteSerializer,
    ReceiptSerializer,
    RequestPortalQuoteSerializer,
    ReturnSerializer,
    ShipmentSerializer,
    SubmitPortalOrderSerializer,
    SupplierOrderSerializer,
    SupplierSerializer,
    WorkCenterSerializer,
    WorkOrderSerializer,
)


def notify_users(users_queryset, message, link=''):
    """Bulk-create one Notification per user in `users_queryset`. Not a
    pub/sub system — just the in-app notification list's write path, reused
    wherever an event needs to tell a set of users something."""
    Notification.objects.bulk_create([
        Notification(company=user.company, user=user, message=message, link=link)
        for user in users_queryset
    ])


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(MeSerializer(request.user).data)


class CompanySettingsView(APIView):
    """One Company per logged-in user to view/edit — a plain APIView, not a
    ViewSet/router, since there's never a list."""
    permission_classes = [IsAuthenticated, CompanySettingsPermission]

    def get(self, request):
        return Response(CompanySerializer(request.user.company).data)

    def patch(self, request):
        serializer = CompanySerializer(request.user.company, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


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


def _guess_po_number(text):
    """Best-effort regex guess at a PO number in raw extracted PDF text — for
    a human to review/correct before submitting through the real
    POST /api/purchase-orders/ flow, not a guaranteed-accurate parse.

    Tries a labeled form first ("PO Number: PO-9999", "PO #: 9999") so the
    label word itself ("Number"/"No"/"#") is never mistaken for the value;
    falls back to a bare "PO-<code>" pattern anywhere in the text."""
    match = re.search(r'PO\s*(?:Number|No\.?|#)?\s*[:#-]\s*([A-Z0-9][A-Z0-9-]*)', text, re.IGNORECASE)
    if match:
        return match.group(1)
    match = re.search(r'\bPO-[A-Z0-9]+\b', text, re.IGNORECASE)
    return match.group(0) if match else None


def _guess_due_date(text):
    """Best-effort guess at a due date in raw extracted PDF text (ISO or
    slash-separated), same caveats as `_guess_po_number`."""
    match = re.search(r'\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}', text)
    return match.group(0) if match else None


class POImportParseView(APIView):
    """One-shot best-effort PDF text/field extraction for a human to review
    before creating the PO through the existing POST /api/purchase-orders/
    endpoint — this view never persists anything itself."""
    permission_classes = [IsAuthenticated, PurchaseOrderPermission]

    def post(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({'detail': 'No file uploaded.'}, status=400)
        try:
            reader = PdfReader(file)
            raw_text = '\n'.join(page.extract_text() or '' for page in reader.pages)
        except PyPdfError:
            return Response({'detail': 'Could not read file as PDF.'}, status=400)
        guessed = {
            'po_number': _guess_po_number(raw_text),
            'due_date': _guess_due_date(raw_text),
        }
        return Response({'raw_text': raw_text, 'guessed': guessed})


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


def _open_job_counts(company):
    """work_center_id -> count of currently-open WorkOrders (same
    "complete qty < po_line qty" definition of open as
    ShopFloorBoardView.work_center_load) for the whole company. Shared so
    ScheduleSuggestionsView's load-balancing uses the same notion of "open"
    rather than redefining it."""
    counts = {}
    work_orders = (
        WorkOrder.objects.filter(work_center__isnull=False, po_line__purchase_order__company=company)
        .select_related('po_line')
        .prefetch_related('moves')
    )
    for wo in work_orders:
        if _stage_distribution(wo)['complete'] < wo.po_line.qty:
            counts[wo.work_center_id] = counts.get(wo.work_center_id, 0) + 1
    return counts


class ScheduleSuggestionsView(APIView):
    """Read-only scheduling helper (spec M13): for every WorkOrder with no
    work_center yet, suggest the least-loaded work center among the ones its
    po_line's routing steps reference, starting today.
    # ponytail: naive "least-loaded-now + today" heuristic, not a real
    # finite-capacity backward scheduler from due_date — upgrade to one if
    # due-date risk needs to drive the suggestion."""
    permission_classes = [IsAuthenticated, RolePermission]

    def get(self, request):
        company = request.user.company
        open_counts = _open_job_counts(company)
        work_orders = (
            WorkOrder.objects.filter(work_center__isnull=True, po_line__purchase_order__company=company)
            .select_related('po_line', 'po_line__purchase_order')
            .prefetch_related('po_line__routing_steps__work_center')
        )
        suggestions = []
        for wo in work_orders:
            candidates = {step.work_center for step in wo.po_line.routing_steps.all()}
            if not candidates:
                continue
            best = min(candidates, key=lambda wc: (open_counts.get(wc.id, 0), wc.id))
            suggestions.append({
                'work_order_id': wo.id,
                'po_number': wo.po_line.purchase_order.po_number,
                'drawing_no': wo.po_line.drawing_no,
                'suggested_work_center_id': best.id,
                'suggested_work_center_name': best.name,
                'suggested_date': str(timezone.localdate()),
            })
        return Response({'suggestions': suggestions})


class ShipmentViewSet(viewsets.ModelViewSet):
    queryset = Shipment.objects.all().select_related(
        'work_order', 'work_order__po_line', 'work_order__po_line__purchase_order',
    )
    serializer_class = ShipmentSerializer
    permission_classes = [IsAuthenticated, ShipmentPermission]

    def get_queryset(self):
        return super().get_queryset().filter(work_order__po_line__purchase_order__company=self.request.user.company)


class InvoiceViewSet(CompanyScopedMixin, viewsets.ModelViewSet):
    queryset = Invoice.objects.all().select_related('shipment', 'customer').prefetch_related('payments')
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, InvoicePermission]

    @action(detail=True, methods=['post'], url_path='payments')
    def add_payment(self, request, pk=None):
        invoice = self.get_object()
        serializer = PaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            payment = serializer.save(invoice=invoice, recorded_by=request.user)
            total_paid = invoice.payments.aggregate(total=Sum('amount'))['total'] or Decimal('0')
            if total_paid >= invoice.amount:
                invoice.status = 'paid'
                invoice.save()
        return Response(serializer.data, status=201)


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


class MessageViewSet(CompanyScopedMixin, viewsets.ModelViewSet):
    """Internal/staff side: sales can see and reply to customer messages.
    Denies the `customer` role via the normal RolePermission base — customers
    use the separate portal/messages endpoint below instead."""
    queryset = Message.objects.all().select_related('customer', 'purchase_order')
    serializer_class = InternalMessageSerializer
    permission_classes = [IsAuthenticated, MessagePermission]


class ReturnViewSet(CompanyScopedMixin, viewsets.ModelViewSet):
    queryset = Return.objects.all().select_related('purchase_order')
    serializer_class = ReturnSerializer
    permission_classes = [IsAuthenticated, ReturnPermission]


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """A notification belongs to a specific user, not scoped by role/company
    the usual way — just by who it's for. Any authenticated user (including
    `customer`) can see their own, so this deliberately skips RolePermission
    (which denies `customer` outright)."""
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)

    @action(detail=True, methods=['post'], url_path='mark-read')
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save()
        return Response(NotificationSerializer(notification).data)


# --- Customer portal views ---

class MyOrdersViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PurchaseOrder.objects.none()
    serializer_class = PortalPurchaseOrderSerializer
    permission_classes = [IsAuthenticated, CustomerPortalPermission]

    def get_queryset(self):
        return PurchaseOrder.objects.filter(customer=self.request.user.customer).prefetch_related('lines')

    @action(detail=False, methods=['post'], url_path='submit')
    def submit(self, request):
        """Customer "Submit PO" — creates a PO header only (no lines yet,
        same reasoning as Quote.convert_to_po): staff adds drawings/BOM
        through the normal PO editing flow afterward."""
        serializer = SubmitPortalOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        po = PurchaseOrder.objects.create(
            company=request.user.company,
            customer=request.user.customer,
            po_number=serializer.validated_data['po_number'],
            po_date=timezone.now().date(),
            due_date=serializer.validated_data['due_date'],
            status='new',
            notes=serializer.validated_data['notes'],
        )
        return Response(PortalPurchaseOrderSerializer(po).data, status=201)


class MyQuotesViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Quote.objects.none()
    serializer_class = QuoteSerializer
    permission_classes = [IsAuthenticated, CustomerPortalPermission]

    def get_queryset(self):
        return Quote.objects.filter(customer=self.request.user.customer)

    @action(detail=False, methods=['post'], url_path='request')
    def request_quote(self, request):
        """Customer "Request a quote" — price is left for Sales to fill in
        after review, so it's created at 0 pending that."""
        serializer = RequestPortalQuoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quote = Quote.objects.create(
            company=request.user.company,
            quote_no=f'RFQ-{uuid.uuid4().hex[:8].upper()}',
            customer=request.user.customer,
            part_description=serializer.validated_data['part_description'],
            quantity=serializer.validated_data['quantity'],
            price=Decimal('0'),
            status='pending',
        )
        return Response(QuoteSerializer(quote).data, status=201)

    def _decide(self, request, pk, new_status):
        quote = self.get_object()
        if quote.status != 'pending':
            return Response({'detail': 'Only a pending quote can be accepted/rejected.'}, status=400)
        quote.status = new_status
        quote.save()
        return Response(QuoteSerializer(quote).data)

    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        return self._decide(request, pk, 'approved')

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        return self._decide(request, pk, 'rejected')


class MyShipmentsViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Shipment.objects.none()
    serializer_class = PortalShipmentSerializer
    permission_classes = [IsAuthenticated, CustomerPortalPermission]

    def get_queryset(self):
        return Shipment.objects.filter(work_order__po_line__purchase_order__customer=self.request.user.customer)


class MyInvoicesViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Invoice.objects.none()
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, CustomerPortalPermission]

    def get_queryset(self):
        return Invoice.objects.filter(customer=self.request.user.customer).prefetch_related('payments')


class MyMessagesViewSet(viewsets.ModelViewSet):
    queryset = Message.objects.none()
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated, CustomerPortalPermission]

    def get_queryset(self):
        return Message.objects.filter(customer=self.request.user.customer)

    def perform_create(self, serializer):
        # A customer can only ever message as themselves — override whatever
        # the client sends for these three fields.
        message = serializer.save(
            customer=self.request.user.customer,
            company=self.request.user.company,
            from_customer=True,
        )
        # Proof-of-concept wiring for Notification (M12): this one event is
        # the pattern, not a general event bus — see other events' own
        # milestones for whether they get the same treatment.
        sales_users = User.objects.filter(company=message.company, role='sales')
        notify_users(sales_users, f'New message from {message.customer.name}: {message.subject}')
