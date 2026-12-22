from django.core.management.base import BaseCommand

from core.models import Company, Customer, Inspection, Inventory, Material, Message, Part, POLine, PurchaseOrder, Quote, Return, Supplier, SupplierOrder, User, WorkCenter, WorkOrder


class Command(BaseCommand):
    help = 'Seed example master-data rows for manual testing.'

    def handle(self, *args, **options):
        # Reuse the admin user's existing tenant if there is one, so this stays
        # idempotent against a DB that already has data from before multi-tenancy
        # (ponytail: a fresh DB has no admin user yet, so it falls back to creating one).
        admin_user = User.objects.filter(username='admin').first()
        if admin_user:
            company = admin_user.company
        else:
            company, created = Company.objects.get_or_create(name='Demo Shop')
            self.stdout.write(f'company {company.name}: {"created" if created else "exists"}')

        customers = [
            dict(name='Acme Manufacturing', contact_name='Raj Mehta', email='raj@acme.test', phone='9876543210', address='Plot 12, MIDC, Pune', company=company),
            dict(name='Bluechip Auto Components', contact_name='Sunita Rao', email='sunita@bluechip.test', phone='9123456780', address='Sector 5, Gurgaon', company=company),
        ]
        for c in customers:
            obj, created = Customer.objects.get_or_create(name=c['name'], defaults=c)
            self.stdout.write(f'customer {obj.name}: {"created" if created else "exists"}')

        suppliers = [
            dict(name='Steel Traders Co.', contact_name='Vikram Shah', email='vikram@steeltraders.test', phone='9988776655', address='Industrial Area, Nashik', company=company),
            dict(name='Precision Tools Pvt Ltd', contact_name='Anita Desai', email='anita@precisiontools.test', phone='9871234560', address='GIDC, Ahmedabad', company=company),
        ]
        for s in suppliers:
            obj, created = Supplier.objects.get_or_create(name=s['name'], defaults=s)
            self.stdout.write(f'supplier {obj.name}: {"created" if created else "exists"}')

        materials = [
            dict(code='MS-001', name='Mild Steel Round Bar', unit='kg', company=company),
            dict(code='AL-002', name='Aluminium 6061 Sheet', unit='kg', company=company),
            dict(code='SS-003', name='Stainless Steel 304 Rod', unit='kg', company=company),
        ]
        for m in materials:
            obj, created = Material.objects.get_or_create(code=m['code'], defaults=m)
            self.stdout.write(f'material {obj.code}: {"created" if created else "exists"}')

        ms = Material.objects.get(code='MS-001')
        al = Material.objects.get(code='AL-002')
        parts = [
            dict(drawing_no='DWG-1001', rev='A', description='Flange bracket', material=ms, unit='pcs', company=company),
            dict(drawing_no='DWG-1002', rev='B', description='Mounting plate', material=al, unit='pcs', company=company),
        ]
        for p in parts:
            obj, created = Part.objects.get_or_create(drawing_no=p['drawing_no'], rev=p['rev'], defaults=p)
            self.stdout.write(f'part {obj.drawing_no} rev {obj.rev}: {"created" if created else "exists"}')

        work_centers = [
            dict(code='WC-LATHE1', name='CNC Lathe 1', company=company),
            dict(code='WC-MILL1', name='VMC Mill 1', company=company),
            dict(code='WC-WELD1', name='Welding Bay 1', company=company),
        ]
        for w in work_centers:
            obj, created = WorkCenter.objects.get_or_create(code=w['code'], defaults=w)
            self.stdout.write(f'work-center {obj.code}: {"created" if created else "exists"}')

        for role, _label in User.ROLE_CHOICES:
            username = f'test_{role}'
            user, created = User.objects.get_or_create(username=username, defaults={'role': role, 'email': f'{username}@example.test', 'company': company})
            if created:
                user.set_password('password123')
                user.save()
            self.stdout.write(f'user {username} ({role}): {"created" if created else "exists"}')

        acme = Customer.objects.get(name='Acme Manufacturing', company=company)

        test_customer_user = User.objects.get(username='test_customer')
        if test_customer_user.customer_id != acme.id:
            test_customer_user.customer = acme
            test_customer_user.save()
        self.stdout.write(f'user test_customer linked to customer {acme.name}')

        po, po_created = PurchaseOrder.objects.get_or_create(
            po_number='PO-24101',
            defaults=dict(
                company=company,
                customer=acme,
                po_date='2026-11-20',
                due_date='2026-12-18',
                partial_shipments=True,
                cert_required=True,
                status='in_production',
                notes='Demo PO seeded for testing the flow end to end.',
            ),
        )
        if po_created:
            POLine.objects.bulk_create([
                POLine(purchase_order=po, line_no=1, drawing_no='DWG-1001', rev='C', description='Valve body', qty=50),
                POLine(purchase_order=po, line_no=2, drawing_no='DWG-1002', rev='B', description='End cap', qty=100),
            ])
        self.stdout.write(f'purchase-order {po.po_number}: {"created" if po_created else "exists"}')

        quote, quote_created = Quote.objects.get_or_create(
            quote_no='QT-9001',
            defaults=dict(
                company=company,
                customer=acme,
                part_description='Custom bracket, 6061 aluminium',
                quantity=25,
                price='1250.00',
                status='pending',
            ),
        )
        self.stdout.write(f'quote {quote.quote_no}: {"created" if quote_created else "exists"}')

        # PO-24101 was seeded before M3 added BOM support, so it has no BOM
        # items for the Inventory Check report to match against. Seed a few
        # standalone Inventory rows so the page has something to show.
        inventory_rows = [
            dict(item_type='raw_material', description='6061-T6 Round 2.0"', unit='ft', on_hand=40, company=company),
            dict(item_type='purchased_component', description='Hex Bolt M8x25', unit='pcs', on_hand=250, company=company),
            dict(item_type='raw_material', description='Steel rod', unit='kg', on_hand=10, company=company),
        ]
        for inv in inventory_rows:
            obj, created = Inventory.objects.get_or_create(
                company=company, item_type=inv['item_type'], description=inv['description'], unit=inv['unit'],
                defaults=inv,
            )
            self.stdout.write(f'inventory {obj.description}: {"created" if created else "exists"}')

        steel_supplier = Supplier.objects.get(name='Steel Traders Co.', company=company)
        steel_inv = Inventory.objects.get(company=company, description='Steel rod', unit='kg')
        supplier_order, so_created = SupplierOrder.objects.get_or_create(
            order_no='SO-5001',
            defaults=dict(
                company=company,
                supplier=steel_supplier,
                inventory=steel_inv,
                qty=50,
                order_date='2026-12-01',
                eta='2026-12-28',
                status='ordered',
            ),
        )
        self.stdout.write(f'supplier-order {supplier_order.order_no}: {"created" if so_created else "exists"}')

        po_line_1001 = POLine.objects.get(purchase_order=po, drawing_no='DWG-1001')
        work_order, wo_created = WorkOrder.objects.get_or_create(
            po_line=po_line_1001,
            defaults=dict(due_date=po.due_date, priority='normal'),
        )
        self.stdout.write(f'work-order for {po_line_1001.drawing_no}: {"created" if wo_created else "exists"}')

        # ponytail: Inspection has no natural unique key, so (work_order, inspection_type)
        # is used as a reasonable idempotency key for seeding even though the model doesn't enforce it.
        inspection, insp_created = Inspection.objects.get_or_create(
            work_order=work_order,
            inspection_type='final',
            defaults=dict(qty=work_order.po_line.qty, result='pending'),
        )
        self.stdout.write(f'inspection for {work_order}: {"created" if insp_created else "exists"}')

        # No Shipment seeded here on purpose: the demo work order has 0 qty at the
        # 'complete' stage and its seeded inspection is 'pending', so creating one
        # would either violate ShipmentSerializer's validation (final inspection not
        # passed / qty exceeds ready) or require faking an unrealistic shop-floor state.

        # No Invoice seeded either: Invoice.shipment is required and there's no
        # Shipment above to invoice against (see the note above this one).

        message, msg_created = Message.objects.get_or_create(
            customer=acme,
            subject='Status on PO-24101?',
            defaults=dict(
                company=company,
                purchase_order=po,
                body='Hi, just checking on the progress of our order, any update?',
                from_customer=True,
            ),
        )
        self.stdout.write(f'message {message.subject!r}: {"created" if msg_created else "exists"}')

        ret, ret_created = Return.objects.get_or_create(
            purchase_order=po,
            problem='Valve body out of tolerance on bore diameter',
            defaults=dict(company=company, qty=2, status='pending'),
        )
        self.stdout.write(f'return on {po.po_number}: {"created" if ret_created else "exists"}')

        self.stdout.write(self.style.SUCCESS('Demo data seeded.'))
