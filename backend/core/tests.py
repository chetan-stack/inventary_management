from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import (
    BOMItem,
    Company,
    Customer,
    Inspection,
    Inventory,
    JobMove,
    Material,
    POLine,
    POReviewNote,
    PurchaseOrder,
    Quote,
    Receipt,
    RoutingStep,
    Shipment,
    Supplier,
    SupplierOrder,
    WorkCenter,
    WorkOrder,
)
from .views import work_order_passed_final_inspection

User = get_user_model()


class CustomerApiTests(APITestCase):
    def test_unauthenticated_request_is_401(self):
        response = self.client.get('/api/customers/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_create_and_list_roundtrip(self):
        company = Company.objects.create(name='Tester Co')
        user = User.objects.create_user(username='tester', password='pass12345', role='admin', company=company)
        token_resp = self.client.post('/api/token/', {'username': 'tester', 'password': 'pass12345'})
        self.assertEqual(token_resp.status_code, status.HTTP_200_OK)
        access = token_resp.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        create_resp = self.client.post('/api/customers/', {'name': 'Acme Corp'})
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)

        list_resp = self.client.get('/api/customers/')
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        names = [c['name'] for c in list_resp.data]
        self.assertIn('Acme Corp', names)


class PurchaseOrderApiTests(APITestCase):
    def setUp(self):
        company = Company.objects.create(name='PO Tester Co')
        user = User.objects.create_user(username='po_tester', password='pass12345', role='sales', company=company)
        token_resp = self.client.post('/api/token/', {'username': 'po_tester', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")
        self.customer = Customer.objects.create(name='Acme Corp', company=company)
        self.work_center = WorkCenter.objects.create(company=company, code='WC-1', name='Lathe')

    def test_nested_lines_created_and_replaced_on_update(self):
        payload = {
            'po_number': 'PO-1001',
            'customer': self.customer.id,
            'po_date': '2026-01-01',
            'due_date': '2026-02-01',
            'lines': [
                {'drawing_no': 'DWG-1', 'qty': 5},
                {'drawing_no': 'DWG-2', 'qty': 10},
            ],
        }
        create_resp = self.client.post('/api/purchase-orders/', payload, format='json')
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        po_id = create_resp.data['id']
        lines = list(POLine.objects.filter(purchase_order_id=po_id).order_by('line_no'))
        self.assertEqual(len(lines), 2)
        self.assertEqual([l.line_no for l in lines], [1, 2])

        patch_payload = {'lines': [{'drawing_no': 'DWG-3', 'qty': 1}]}
        patch_resp = self.client.patch(f'/api/purchase-orders/{po_id}/', patch_payload, format='json')
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        remaining = list(POLine.objects.filter(purchase_order_id=po_id))
        self.assertEqual(len(remaining), 1)
        self.assertEqual(remaining[0].drawing_no, 'DWG-3')
        self.assertEqual(remaining[0].line_no, 1)

    def test_nested_bom_and_routing_created_and_replaced_on_update(self):
        payload = {
            'po_number': 'PO-2001',
            'customer': self.customer.id,
            'po_date': '2026-01-01',
            'due_date': '2026-02-01',
            'lines': [
                {
                    'drawing_no': 'DWG-1',
                    'qty': 5,
                    'qty_per_piece': '1.500',
                    'bom_items': [
                        {'item_type': 'raw_material', 'description': 'Steel rod', 'qty_per_piece': '0.500', 'unit': 'kg'},
                        {'item_type': 'purchased_component', 'description': 'Bolt', 'qty_per_piece': '4.000', 'unit': 'pcs'},
                    ],
                    'routing_steps': [
                        {'work_center': self.work_center.id, 'operation': 'Turning', 'hours_per_piece': '0.25'},
                    ],
                },
            ],
        }
        create_resp = self.client.post('/api/purchase-orders/', payload, format='json')
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        po_id = create_resp.data['id']
        line = POLine.objects.get(purchase_order_id=po_id)
        bom_items = list(BOMItem.objects.filter(po_line=line).order_by('item_no'))
        routing_steps = list(RoutingStep.objects.filter(po_line=line).order_by('step_no'))
        self.assertEqual([b.item_no for b in bom_items], [1, 2])
        self.assertEqual([r.step_no for r in routing_steps], [1])

        line_resp_data = create_resp.data['lines'][0]
        self.assertEqual(len(line_resp_data['bom_items']), 2)
        self.assertEqual(len(line_resp_data['routing_steps']), 1)

        patch_payload = {
            'lines': [
                {
                    'drawing_no': 'DWG-1',
                    'qty': 5,
                    'bom_items': [
                        {'item_type': 'outside_process', 'description': 'Anodizing', 'qty_per_piece': '1.000', 'unit': 'pcs'},
                    ],
                },
            ],
        }
        patch_resp = self.client.patch(f'/api/purchase-orders/{po_id}/', patch_payload, format='json')
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        new_line = POLine.objects.get(purchase_order_id=po_id)
        remaining_bom = list(BOMItem.objects.filter(po_line=new_line))
        self.assertEqual(len(remaining_bom), 1)
        self.assertEqual(remaining_bom[0].description, 'Anodizing')
        self.assertEqual(remaining_bom[0].item_no, 1)
        self.assertEqual(RoutingStep.objects.filter(po_line=new_line).count(), 0)
        self.assertFalse(BOMItem.objects.filter(pk__in=[b.id for b in bom_items]).exists())

    def test_review_note_added_via_action_and_visible_on_get(self):
        payload = {
            'po_number': 'PO-3001',
            'customer': self.customer.id,
            'po_date': '2026-01-01',
            'due_date': '2026-02-01',
            'lines': [{'drawing_no': 'DWG-1', 'qty': 5}],
        }
        create_resp = self.client.post('/api/purchase-orders/', payload, format='json')
        po_id = create_resp.data['id']

        note_resp = self.client.post(
            f'/api/purchase-orders/{po_id}/review-notes/',
            {'check_item': 'Drawing revision matches PO', 'result': 'OK', 'status': 'ok'},
            format='json',
        )
        self.assertEqual(note_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(POReviewNote.objects.filter(purchase_order_id=po_id).count(), 1)

        get_resp = self.client.get(f'/api/purchase-orders/{po_id}/')
        self.assertEqual(len(get_resp.data['review_notes']), 1)
        self.assertEqual(get_resp.data['review_notes'][0]['check_item'], 'Drawing revision matches PO')


class CompanyIsolationApiTests(APITestCase):
    def setUp(self):
        self.company_a = Company.objects.create(name='Company A')
        self.company_b = Company.objects.create(name='Company B')
        User.objects.create_user(username='user_a', password='pass12345', role='admin', company=self.company_a)
        User.objects.create_user(username='user_b', password='pass12345', role='admin', company=self.company_b)

    def _login(self, username):
        token_resp = self.client.post('/api/token/', {'username': username, 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

    def test_customer_not_visible_to_other_company(self):
        self._login('user_a')
        create_resp = self.client.post('/api/customers/', {'name': 'A-Only Customer'})
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        customer_id = create_resp.data['id']

        self._login('user_b')
        list_resp = self.client.get('/api/customers/')
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(list_resp.data, [])

        detail_resp = self.client.get(f'/api/customers/{customer_id}/')
        self.assertEqual(detail_resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_purchase_order_not_visible_to_other_company(self):
        self._login('user_a')
        customer = Customer.objects.create(name='Acme Corp', company=self.company_a)
        po = PurchaseOrder.objects.create(
            company=self.company_a,
            po_number='PO-A-1',
            customer=customer,
            po_date='2026-01-01',
            due_date='2026-02-01',
        )

        self._login('user_b')
        list_resp = self.client.get('/api/purchase-orders/')
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(list_resp.data, [])

        detail_resp = self.client.get(f'/api/purchase-orders/{po.id}/')
        self.assertEqual(detail_resp.status_code, status.HTTP_404_NOT_FOUND)


class RolePermissionApiTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name='Role Tester Co')
        for role in ('admin', 'sales', 'purchase', 'customer', 'engineer'):
            User.objects.create_user(
                username=f'role_{role}', password='pass12345', role=role, company=self.company,
            )
        self.customer = Customer.objects.create(name='Acme Corp', company=self.company)
        self.po = PurchaseOrder.objects.create(
            company=self.company, po_number='PO-ROLE-1', customer=self.customer,
            po_date='2026-01-01', due_date='2026-02-01',
        )
        self.material = Material.objects.create(company=self.company, code='MAT-1', name='Steel', unit='kg')
        self.work_center = WorkCenter.objects.create(company=self.company, code='WC-1', name='Lathe')

    def _login(self, role):
        token_resp = self.client.post('/api/token/', {'username': f'role_{role}', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

    def test_sales_can_write_customer_and_purchase_order(self):
        self._login('sales')
        create_resp = self.client.post('/api/customers/', {'name': 'Sales Created Co'})
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        patch_resp = self.client.patch(f'/api/purchase-orders/{self.po.id}/', {'notes': 'updated'})
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        delete_resp = self.client.delete(f'/api/customers/{create_resp.data["id"]}/')
        self.assertEqual(delete_resp.status_code, status.HTTP_204_NO_CONTENT)

    def test_engineer_can_update_po_lines_but_purchase_cannot(self):
        self._login('engineer')
        patch_resp = self.client.patch(
            f'/api/purchase-orders/{self.po.id}/',
            {'lines': [{'drawing_no': 'DWG-ENG', 'qty': 1}]},
            format='json',
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)

        self._login('purchase')
        patch_resp = self.client.patch(f'/api/purchase-orders/{self.po.id}/', {'notes': 'nope'})
        self.assertEqual(patch_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_purchase_role_is_read_only_on_customer_and_po(self):
        self._login('purchase')
        list_resp = self.client.get('/api/customers/')
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        po_list_resp = self.client.get('/api/purchase-orders/')
        self.assertEqual(po_list_resp.status_code, status.HTTP_200_OK)

        create_resp = self.client.post('/api/customers/', {'name': 'Should Fail Co'})
        self.assertEqual(create_resp.status_code, status.HTTP_403_FORBIDDEN)
        patch_resp = self.client.patch(f'/api/purchase-orders/{self.po.id}/', {'notes': 'nope'})
        self.assertEqual(patch_resp.status_code, status.HTTP_403_FORBIDDEN)
        delete_resp = self.client.delete(f'/api/customers/{self.customer.id}/')
        self.assertEqual(delete_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_customer_role_denied_on_list(self):
        self._login('customer')
        self.assertEqual(self.client.get('/api/customers/').status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get('/api/purchase-orders/').status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_write_everything_including_no_role_resources(self):
        self._login('admin')
        material_resp = self.client.post('/api/materials/', {'code': 'MAT-2', 'name': 'Alu', 'unit': 'kg'})
        self.assertEqual(material_resp.status_code, status.HTTP_201_CREATED)
        wc_resp = self.client.post('/api/work-centers/', {'code': 'WC-2', 'name': 'Mill'})
        self.assertEqual(wc_resp.status_code, status.HTTP_201_CREATED)

    def test_non_admin_non_matching_role_cannot_write_material_or_workcenter(self):
        self._login('sales')
        material_resp = self.client.post('/api/materials/', {'code': 'MAT-3', 'name': 'Brass', 'unit': 'kg'})
        self.assertEqual(material_resp.status_code, status.HTTP_403_FORBIDDEN)
        wc_resp = self.client.post('/api/work-centers/', {'code': 'WC-3', 'name': 'Drill'})
        self.assertEqual(wc_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_only_admin_can_read_audit_log(self):
        self._login('admin')
        self.assertEqual(self.client.get('/api/audit-log/').status_code, status.HTTP_200_OK)
        self._login('sales')
        self.assertEqual(self.client.get('/api/audit-log/').status_code, status.HTTP_403_FORBIDDEN)
        self._login('purchase')
        self.assertEqual(self.client.get('/api/audit-log/').status_code, status.HTTP_403_FORBIDDEN)


class InventoryApiTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name='Inventory Tester Co')
        for role in ('store', 'purchase'):
            User.objects.create_user(username=f'inv_{role}', password='pass12345', role=role, company=self.company)
        self.other_company = Company.objects.create(name='Other Co')
        Inventory.objects.create(
            company=self.other_company, item_type='raw_material', description='Other steel', unit='kg', on_hand=5,
        )

    def _login(self, role):
        token_resp = self.client.post('/api/token/', {'username': f'inv_{role}', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

    def test_store_can_write_purchase_read_only(self):
        self._login('store')
        create_resp = self.client.post('/api/inventory/', {
            'item_type': 'raw_material', 'description': 'Steel rod', 'unit': 'kg', 'on_hand': '10.000',
        })
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        inv_id = create_resp.data['id']
        patch_resp = self.client.patch(f'/api/inventory/{inv_id}/', {'on_hand': '20.000'})
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)

        self._login('purchase')
        list_resp = self.client.get('/api/inventory/')
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        write_resp = self.client.post('/api/inventory/', {
            'item_type': 'raw_material', 'description': 'Should fail', 'unit': 'kg', 'on_hand': '1',
        })
        self.assertEqual(write_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_cross_company_inventory_invisible(self):
        self._login('store')
        list_resp = self.client.get('/api/inventory/')
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        descriptions = [row['description'] for row in list_resp.data]
        self.assertNotIn('Other steel', descriptions)


class InventoryCheckApiTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name='Check Tester Co')
        for role in ('store', 'customer'):
            User.objects.create_user(username=f'chk_{role}', password='pass12345', role=role, company=self.company)
        customer = Customer.objects.create(name='Acme Corp', company=self.company)
        po = PurchaseOrder.objects.create(
            company=self.company, po_number='PO-CHK-1', customer=customer,
            po_date='2026-01-01', due_date='2026-02-01',
        )
        line = POLine.objects.create(purchase_order=po, line_no=1, drawing_no='DWG-1', qty=10)
        self.bom_item = BOMItem.objects.create(
            po_line=line, item_no=1, item_type='raw_material', description='Steel rod',
            qty_per_piece='0.500', unit='kg',
        )
        # required = qty(10) * qty_per_piece(0.5) = 5.000

    def _login(self, role):
        token_resp = self.client.post('/api/token/', {'username': f'chk_{role}', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

    def test_status_flips_from_order_now_to_ok_as_on_hand_rises(self):
        self._login('store')
        Inventory.objects.create(
            company=self.company, item_type='raw_material', description='Steel rod', unit='kg', on_hand='2.000',
        )
        resp = self.client.get('/api/inventory-check/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        row = resp.data['rows'][0]
        self.assertEqual(row['status'], 'ORDER NOW')
        self.assertEqual(row['required'], '5.000')
        self.assertEqual(row['short'], '3.000')

        inv = Inventory.objects.get(company=self.company, description='Steel rod')
        inv.on_hand = '5.000'
        inv.save()
        resp = self.client.get('/api/inventory-check/')
        row = resp.data['rows'][0]
        self.assertEqual(row['status'], 'OK')
        self.assertEqual(row['short'], '0.000')

    def test_customer_role_denied(self):
        self._login('customer')
        resp = self.client.get('/api/inventory-check/')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_on_order_pushes_status_to_on_order_or_order_now(self):
        self._login('store')
        inv = Inventory.objects.create(
            company=self.company, item_type='raw_material', description='Steel rod', unit='kg', on_hand='2.000',
        )
        supplier = Supplier.objects.create(name='Steel Supplier', company=self.company)
        SupplierOrder.objects.create(
            company=self.company, order_no='SO-CHK-1', supplier=supplier, inventory=inv, qty='2.000',
            order_date='2026-01-01', status='ordered',
        )
        # on_hand 2 + on_order 2 = 4 < required 5 -> still ORDER NOW
        resp = self.client.get('/api/inventory-check/')
        row = resp.data['rows'][0]
        self.assertEqual(row['status'], 'ORDER NOW')
        self.assertEqual(row['on_order'], '2.000')

        SupplierOrder.objects.create(
            company=self.company, order_no='SO-CHK-2', supplier=supplier, inventory=inv, qty='1.000',
            order_date='2026-01-01', status='ordered',
        )
        # on_hand 2 + on_order 3 = 5 >= required 5 -> ON ORDER
        resp = self.client.get('/api/inventory-check/')
        row = resp.data['rows'][0]
        self.assertEqual(row['status'], 'ON ORDER')
        self.assertEqual(row['on_order'], '3.000')
        self.assertEqual(resp.data['summary'][0], {'po_number': 'PO-CHK-1', 'ok': 0, 'on_order': 1, 'order_now': 0})

    def test_received_supplier_order_does_not_count_as_on_order(self):
        self._login('store')
        inv = Inventory.objects.create(
            company=self.company, item_type='raw_material', description='Steel rod', unit='kg', on_hand='2.000',
        )
        supplier = Supplier.objects.create(name='Steel Supplier', company=self.company)
        SupplierOrder.objects.create(
            company=self.company, order_no='SO-CHK-3', supplier=supplier, inventory=inv, qty='10.000',
            order_date='2026-01-01', status='received',
        )
        resp = self.client.get('/api/inventory-check/')
        row = resp.data['rows'][0]
        self.assertEqual(row['on_order'], '0.000')
        self.assertEqual(row['status'], 'ORDER NOW')


class SupplierOrderApiTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name='Supplier Order Tester Co')
        for role in ('purchase', 'store'):
            User.objects.create_user(username=f'so_{role}', password='pass12345', role=role, company=self.company)
        self.supplier = Supplier.objects.create(name='Steel Traders', company=self.company)
        self.inventory = Inventory.objects.create(
            company=self.company, item_type='raw_material', description='Steel rod', unit='kg', on_hand='10.000',
        )

    def _login(self, role):
        token_resp = self.client.post('/api/token/', {'username': f'so_{role}', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

    def _create_order(self, order_no='SO-1001'):
        return SupplierOrder.objects.create(
            company=self.company, order_no=order_no, supplier=self.supplier, inventory=self.inventory,
            qty='20.000', order_date='2026-01-01', status='ordered',
        )

    def test_purchase_can_write_store_is_read_only(self):
        self._login('purchase')
        create_resp = self.client.post('/api/supplier-orders/', {
            'order_no': 'SO-2001', 'supplier': self.supplier.id, 'inventory': self.inventory.id,
            'qty': '15.000', 'order_date': '2026-01-01',
        })
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        so_id = create_resp.data['id']
        patch_resp = self.client.patch(f'/api/supplier-orders/{so_id}/', {'eta': '2026-02-01'})
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)

        self._login('store')
        list_resp = self.client.get('/api/supplier-orders/')
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        write_resp = self.client.patch(f'/api/supplier-orders/{so_id}/', {'eta': '2026-03-01'})
        self.assertEqual(write_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_store_can_add_receipt_purchase_cannot(self):
        so = self._create_order()

        self._login('purchase')
        forbidden_resp = self.client.post(f'/api/supplier-orders/{so.id}/receipts/', {'qty_received': '5.000'})
        self.assertEqual(forbidden_resp.status_code, status.HTTP_403_FORBIDDEN)

        self._login('store')
        ok_resp = self.client.post(f'/api/supplier-orders/{so.id}/receipts/', {'qty_received': '5.000'})
        self.assertEqual(ok_resp.status_code, status.HTTP_201_CREATED)

    def test_receipt_increases_on_hand_and_updates_status(self):
        so = self._create_order()
        self._login('store')

        resp = self.client.post(f'/api/supplier-orders/{so.id}/receipts/', {'qty_received': '8.000'})
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.on_hand, 18)
        so.refresh_from_db()
        self.assertEqual(so.status, 'in_transit')

        resp = self.client.post(f'/api/supplier-orders/{so.id}/receipts/', {'qty_received': '12.000'})
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.on_hand, 30)
        so.refresh_from_db()
        self.assertEqual(so.status, 'received')
        self.assertEqual(Receipt.objects.filter(supplier_order=so).count(), 2)


class WorkOrderApiTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name='Shop Floor Tester Co')
        for role in ('planner', 'operator', 'store'):
            User.objects.create_user(username=f'sf_{role}', password='pass12345', role=role, company=self.company)
        self.supplier = Supplier.objects.create(name='Outside Vendor', company=self.company)
        customer = Customer.objects.create(name='Acme Corp', company=self.company)
        self.po = PurchaseOrder.objects.create(
            company=self.company, po_number='PO-SF-1', customer=customer,
            po_date='2026-01-01', due_date='2026-02-01',
        )
        self.po_line = POLine.objects.create(purchase_order=self.po, line_no=1, drawing_no='DWG-SF-1', qty=30)
        self.work_center = WorkCenter.objects.create(company=self.company, code='WC-SF-1', name='CNC Mill 1')

    def _login(self, role):
        token_resp = self.client.post('/api/token/', {'username': f'sf_{role}', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

    def test_planner_can_create_work_order_operator_read_only(self):
        self._login('planner')
        create_resp = self.client.post('/api/work-orders/', {'po_line': self.po_line.id, 'due_date': '2026-02-01'})
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        wo_id = create_resp.data['id']

        self._login('operator')
        write_resp = self.client.post('/api/work-orders/', {'po_line': self.po_line.id, 'due_date': '2026-02-01'})
        self.assertEqual(write_resp.status_code, status.HTTP_403_FORBIDDEN)
        read_resp = self.client.get(f'/api/work-orders/{wo_id}/')
        self.assertEqual(read_resp.status_code, status.HTTP_200_OK)

    def test_operator_move_overdraw_rejected_and_valid_move_shifts_qty(self):
        wo = WorkOrder.objects.create(po_line=self.po_line, due_date='2026-02-01')
        self._login('operator')

        overdraw_resp = self.client.post(
            f'/api/work-orders/{wo.id}/moves/',
            {'from_stage': 'material_ordered', 'to_stage': 'inventory_ready', 'qty': 999},
        )
        self.assertEqual(overdraw_resp.status_code, status.HTTP_400_BAD_REQUEST)

        board_before = self.client.get('/api/shop-floor/').data
        card_before = next(c for c in board_before['stages'] if c['stage'] == 'material_ordered')['cards'][0]
        self.assertEqual(card_before['qty'], 30)

        move_resp = self.client.post(
            f'/api/work-orders/{wo.id}/moves/',
            {'from_stage': 'material_ordered', 'to_stage': 'inventory_ready', 'qty': 10},
        )
        self.assertEqual(move_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(JobMove.objects.filter(work_order=wo).count(), 1)

        board_after = self.client.get('/api/shop-floor/').data
        stages_after = {s['stage']: s['cards'] for s in board_after['stages']}
        self.assertEqual(stages_after['material_ordered'][0]['qty'], 20)
        self.assertEqual(stages_after['inventory_ready'][0]['qty'], 10)

    def test_shop_floor_board_default_card_and_work_center_load(self):
        wo = WorkOrder.objects.create(po_line=self.po_line, due_date='2026-02-01', work_center=self.work_center)
        RoutingStep.objects.create(
            po_line=self.po_line, step_no=1, work_center=self.work_center, operation='Milling', hours_per_piece='0.50',
        )
        self._login('planner')
        resp = self.client.get('/api/shop-floor/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        stages = {s['stage']: s['cards'] for s in resp.data['stages']}
        self.assertEqual(len(stages['material_ordered']), 1)
        self.assertEqual(stages['material_ordered'][0]['work_order_id'], wo.id)
        self.assertEqual(stages['material_ordered'][0]['qty'], 30)
        self.assertEqual(stages['inventory_ready'], [])

        load = resp.data['work_center_load']
        self.assertEqual(len(load), 1)
        self.assertEqual(load[0]['work_center'], 'CNC Mill 1')
        self.assertEqual(load[0]['open_jobs'], 1)
        self.assertEqual(load[0]['status'], 'Running')

    def test_planner_can_create_outside_process_job_store_cannot(self):
        wo = WorkOrder.objects.create(po_line=self.po_line, due_date='2026-02-01')
        self._login('planner')
        create_resp = self.client.post('/api/outside-process-jobs/', {
            'work_order': wo.id, 'vendor': self.supplier.id, 'process': 'Anodizing', 'sent_date': '2026-01-10',
        })
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)

        self._login('store')
        forbidden_resp = self.client.post('/api/outside-process-jobs/', {
            'work_order': wo.id, 'vendor': self.supplier.id, 'process': 'Plating', 'sent_date': '2026-01-10',
        })
        self.assertEqual(forbidden_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_work_order_not_visible_to_other_company(self):
        wo = WorkOrder.objects.create(po_line=self.po_line, due_date='2026-02-01')
        other_company = Company.objects.create(name='Other Shop Co')
        User.objects.create_user(username='sf_other', password='pass12345', role='planner', company=other_company)

        token_resp = self.client.post('/api/token/', {'username': 'sf_other', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")
        list_resp = self.client.get('/api/work-orders/')
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(list_resp.data, [])
        detail_resp = self.client.get(f'/api/work-orders/{wo.id}/')
        self.assertEqual(detail_resp.status_code, status.HTTP_404_NOT_FOUND)


class InspectionApiTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name='Quality Tester Co')
        for role in ('quality', 'operator'):
            User.objects.create_user(username=f'qa_{role}', password='pass12345', role=role, company=self.company)
        customer = Customer.objects.create(name='Acme Corp', company=self.company)
        po = PurchaseOrder.objects.create(
            company=self.company, po_number='PO-QA-1', customer=customer,
            po_date='2026-01-01', due_date='2026-02-01',
        )
        self.po_line = POLine.objects.create(purchase_order=po, line_no=1, drawing_no='DWG-QA-1', qty=20)
        self.work_order = WorkOrder.objects.create(po_line=self.po_line, due_date='2026-02-01')

    def _login(self, role):
        token_resp = self.client.post('/api/token/', {'username': f'qa_{role}', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

    def test_quality_can_write_operator_read_only(self):
        self._login('quality')
        create_resp = self.client.post('/api/inspections/', {
            'work_order': self.work_order.id, 'inspection_type': 'final', 'qty': 20, 'result': 'passed',
        })
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        insp_id = create_resp.data['id']

        update_resp = self.client.patch(f'/api/inspections/{insp_id}/', {'result': 'rework'})
        self.assertEqual(update_resp.status_code, status.HTTP_200_OK)

        self._login('operator')
        forbidden_resp = self.client.post('/api/inspections/', {
            'work_order': self.work_order.id, 'inspection_type': 'final', 'qty': 20, 'result': 'passed',
        })
        self.assertEqual(forbidden_resp.status_code, status.HTTP_403_FORBIDDEN)
        read_resp = self.client.get(f'/api/inspections/{insp_id}/')
        self.assertEqual(read_resp.status_code, status.HTTP_200_OK)

    def test_inspection_not_visible_to_other_company(self):
        inspection = Inspection.objects.create(
            work_order=self.work_order, inspection_type='final', qty=20, result='passed',
        )
        other_company = Company.objects.create(name='Other Quality Co')
        User.objects.create_user(username='qa_other', password='pass12345', role='quality', company=other_company)

        token_resp = self.client.post('/api/token/', {'username': 'qa_other', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")
        list_resp = self.client.get('/api/inspections/')
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(list_resp.data, [])
        detail_resp = self.client.get(f'/api/inspections/{inspection.id}/')
        self.assertEqual(detail_resp.status_code, status.HTTP_404_NOT_FOUND)


class WorkOrderPassedFinalInspectionTests(APITestCase):
    def setUp(self):
        company = Company.objects.create(name='Final Inspection Tester Co')
        customer = Customer.objects.create(name='Acme Corp', company=company)
        po = PurchaseOrder.objects.create(
            company=company, po_number='PO-FI-1', customer=customer,
            po_date='2026-01-01', due_date='2026-02-01',
        )
        self.po_line = POLine.objects.create(purchase_order=po, line_no=1, drawing_no='DWG-FI-1', qty=20)
        self.work_order = WorkOrder.objects.create(po_line=self.po_line, due_date='2026-02-01')

    def test_false_with_no_inspections(self):
        self.assertFalse(work_order_passed_final_inspection(self.work_order))

    def test_false_when_passed_qty_short_of_po_line_qty(self):
        Inspection.objects.create(work_order=self.work_order, inspection_type='final', qty=19, result='passed')
        self.assertFalse(work_order_passed_final_inspection(self.work_order))

    def test_true_when_passed_qty_covers_po_line_qty(self):
        Inspection.objects.create(work_order=self.work_order, inspection_type='final', qty=20, result='passed')
        self.assertTrue(work_order_passed_final_inspection(self.work_order))

    def test_false_when_result_is_rework_or_scrap(self):
        Inspection.objects.create(work_order=self.work_order, inspection_type='final', qty=20, result='rework')
        self.assertFalse(work_order_passed_final_inspection(self.work_order))
        Inspection.objects.create(work_order=self.work_order, inspection_type='final', qty=20, result='scrap')
        self.assertFalse(work_order_passed_final_inspection(self.work_order))


class ShipmentApiTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name='Shipment Tester Co')
        for role in ('dispatch', 'quality'):
            User.objects.create_user(username=f'ship_{role}', password='pass12345', role=role, company=self.company)
        self.customer = Customer.objects.create(name='Acme Corp', company=self.company)
        self._po_counter = 0

    def _login(self, role):
        token_resp = self.client.post('/api/token/', {'username': f'ship_{role}', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

    def _make_work_order(self, qty=20, complete_qty=0, passed_qty=None):
        self._po_counter += 1
        po = PurchaseOrder.objects.create(
            company=self.company, po_number=f'PO-SHIP-{self._po_counter}', customer=self.customer,
            po_date='2026-01-01', due_date='2026-02-01',
        )
        po_line = POLine.objects.create(purchase_order=po, line_no=1, drawing_no=f'DWG-SHIP-{self._po_counter}', qty=qty)
        wo = WorkOrder.objects.create(po_line=po_line, due_date='2026-02-01')
        if complete_qty:
            JobMove.objects.create(work_order=wo, from_stage='material_ordered', to_stage='complete', qty=complete_qty)
        if passed_qty is not None:
            Inspection.objects.create(work_order=wo, inspection_type='final', qty=passed_qty, result='passed')
        return po, wo

    def test_create_fails_without_passed_final_inspection(self):
        _, wo = self._make_work_order(qty=20, complete_qty=20)
        self._login('dispatch')
        resp = self.client.post('/api/shipments/', {'work_order': wo.id, 'shipment_no': 'SHP-1', 'qty': 5})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('final inspection', str(resp.data))

    def test_create_fails_when_qty_exceeds_ready(self):
        _, wo = self._make_work_order(qty=20, complete_qty=20, passed_qty=20)
        self._login('dispatch')
        resp = self.client.post('/api/shipments/', {'work_order': wo.id, 'shipment_no': 'SHP-2', 'qty': 25})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('ready qty', str(resp.data))

    def test_valid_shipment_then_overdraw_on_remaining(self):
        _, wo = self._make_work_order(qty=20, complete_qty=20, passed_qty=20)
        self._login('dispatch')
        first_resp = self.client.post('/api/shipments/', {'work_order': wo.id, 'shipment_no': 'SHP-3', 'qty': 15})
        self.assertEqual(first_resp.status_code, status.HTTP_201_CREATED)

        second_resp = self.client.post('/api/shipments/', {'work_order': wo.id, 'shipment_no': 'SHP-4', 'qty': 10})
        self.assertEqual(second_resp.status_code, status.HTTP_400_BAD_REQUEST)

        third_resp = self.client.post('/api/shipments/', {'work_order': wo.id, 'shipment_no': 'SHP-5', 'qty': 5})
        self.assertEqual(third_resp.status_code, status.HTTP_201_CREATED)

    def test_dispatch_can_create_quality_read_only(self):
        _, wo = self._make_work_order(qty=20, complete_qty=20, passed_qty=20)
        self._login('quality')
        forbidden_resp = self.client.post('/api/shipments/', {'work_order': wo.id, 'shipment_no': 'SHP-6', 'qty': 5})
        self.assertEqual(forbidden_resp.status_code, status.HTTP_403_FORBIDDEN)
        read_resp = self.client.get('/api/shipments/')
        self.assertEqual(read_resp.status_code, status.HTTP_200_OK)

        self._login('dispatch')
        create_resp = self.client.post('/api/shipments/', {'work_order': wo.id, 'shipment_no': 'SHP-7', 'qty': 5})
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)

    def test_shipment_not_visible_to_other_company(self):
        _, wo = self._make_work_order(qty=20, complete_qty=20, passed_qty=20)
        shipment = Shipment.objects.create(work_order=wo, shipment_no='SHP-8', qty=5)
        other_company = Company.objects.create(name='Other Shipment Co')
        User.objects.create_user(username='ship_other', password='pass12345', role='dispatch', company=other_company)

        token_resp = self.client.post('/api/token/', {'username': 'ship_other', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")
        list_resp = self.client.get('/api/shipments/')
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(list_resp.data, [])
        detail_resp = self.client.get(f'/api/shipments/{shipment.id}/')
        self.assertEqual(detail_resp.status_code, status.HTTP_404_NOT_FOUND)


class DeliveryProgressApiTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name='Delivery Tester Co')
        User.objects.create_user(username='dp_dispatch', password='pass12345', role='dispatch', company=self.company)
        customer = Customer.objects.create(name='Acme Corp', company=self.company)
        self.po = PurchaseOrder.objects.create(
            company=self.company, po_number='PO-DP-1', customer=customer,
            po_date='2026-01-01', due_date='2026-02-01',
        )
        po_line = POLine.objects.create(purchase_order=self.po, line_no=1, drawing_no='DWG-DP-1', qty=20)
        self.work_order = WorkOrder.objects.create(po_line=po_line, due_date='2026-02-01')
        JobMove.objects.create(work_order=self.work_order, from_stage='material_ordered', to_stage='complete', qty=20)

    def test_fully_complete_work_order_shows_full_qty_as_ready(self):
        token_resp = self.client.post('/api/token/', {'username': 'dp_dispatch', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")
        resp = self.client.get('/api/delivery-progress/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        row = next(r for r in resp.data['rows'] if r['po_number'] == 'PO-DP-1')
        self.assertEqual(row['ready'], 20)
        self.assertEqual(row['delivered'], 0)
        self.assertEqual(row['in_shop'], 0)
        self.assertEqual(row['awaiting'], 0)


class QuoteApiTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name='Quote Tester Co')
        for role in ('sales', 'purchase'):
            User.objects.create_user(username=f'q_{role}', password='pass12345', role=role, company=self.company)
        self.customer = Customer.objects.create(name='Acme Corp', company=self.company)
        self.quote = Quote.objects.create(
            company=self.company, quote_no='QT-1', customer=self.customer,
            part_description='Bracket', quantity=10, price='500.00',
        )

    def _login(self, role):
        token_resp = self.client.post('/api/token/', {'username': f'q_{role}', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

    def test_sales_can_write_purchase_read_only(self):
        self._login('sales')
        create_resp = self.client.post('/api/quotes/', {
            'quote_no': 'QT-2', 'customer': self.customer.id, 'part_description': 'Plate',
            'quantity': 5, 'price': '200.00',
        })
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        patch_resp = self.client.patch(f'/api/quotes/{self.quote.id}/', {'price': '550.00'})
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)

        self._login('purchase')
        list_resp = self.client.get('/api/quotes/')
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        write_resp = self.client.patch(f'/api/quotes/{self.quote.id}/', {'price': '999.00'})
        self.assertEqual(write_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_convert_to_po_creates_linked_po_and_flips_status(self):
        self._login('sales')
        resp = self.client.post(f'/api/quotes/{self.quote.id}/convert/', {
            'po_number': 'PO-FROM-QT-1', 'due_date': '2026-03-01',
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data['po_number'], 'PO-FROM-QT-1')
        self.assertEqual(resp.data['customer'], self.customer.id)
        self.assertEqual(resp.data['lines'], [])

        self.quote.refresh_from_db()
        self.assertEqual(self.quote.status, 'converted')
        self.assertIsNotNone(self.quote.converted_po)
        self.assertEqual(self.quote.converted_po.po_number, 'PO-FROM-QT-1')
        self.assertEqual(PurchaseOrder.objects.get(po_number='PO-FROM-QT-1').lines.count(), 0)

    def test_converting_already_converted_quote_returns_400(self):
        self._login('sales')
        self.client.post(f'/api/quotes/{self.quote.id}/convert/', {
            'po_number': 'PO-FROM-QT-2', 'due_date': '2026-03-01',
        })
        resp = self.client.post(f'/api/quotes/{self.quote.id}/convert/', {
            'po_number': 'PO-FROM-QT-3', 'due_date': '2026-03-01',
        })
        self.assertEqual(resp.status_code, 400)

    def test_quote_not_visible_to_other_company(self):
        other_company = Company.objects.create(name='Other Quote Co')
        User.objects.create_user(username='q_other', password='pass12345', role='sales', company=other_company)
        token_resp = self.client.post('/api/token/', {'username': 'q_other', 'password': 'pass12345'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

        list_resp = self.client.get('/api/quotes/')
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(list_resp.data, [])
        detail_resp = self.client.get(f'/api/quotes/{self.quote.id}/')
        self.assertEqual(detail_resp.status_code, status.HTTP_404_NOT_FOUND)
