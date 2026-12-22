import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { EntityApiFactory } from '../core/entity-api.service';
import { EntityFormComponent, FieldConfig } from '../shared/entity-form.component';
import { environment } from '../../environments/environment';

interface Supplier {
  id: number;
  name: string;
}

interface Inventory {
  id: number;
  description: string;
  unit: string;
}

interface PurchaseOrder {
  id: number;
  po_number: string;
}

interface Receipt {
  id?: number;
  qty_received: string;
  heat_lot_no: string;
  storage_bin: string;
  cert_attached: boolean;
  received_at?: string;
  received_by?: number | null;
}

interface SupplierOrder {
  id?: number;
  order_no: string;
  supplier: number;
  inventory: number;
  qty: string;
  linked_po: number | null;
  linked_drawing_no: string;
  order_date: string;
  eta: string | null;
  status: 'ordered' | 'in_transit' | 'received';
  receipts: Receipt[];
}

const STATUS_OPTIONS: { value: SupplierOrder['status']; label: string }[] = [
  { value: 'ordered', label: 'Ordered' },
  { value: 'in_transit', label: 'In Transit' },
  { value: 'received', label: 'Received' },
];

@Component({
  selector: 'app-supplier-orders',
  imports: [EntityFormComponent, ReactiveFormsModule],
  template: `
    <h1>Supplier Orders</h1>
    <div class="table-toolbar">
      <button class="btn btn-primary" (click)="onAdd()">+ Add</button>
    </div>
    <table class="table">
      <thead>
        <tr>
          <th>Order No</th>
          <th>Supplier</th>
          <th>Inventory</th>
          <th>Qty</th>
          <th>Order Date</th>
          <th>ETA</th>
          <th>Status</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        @for (row of rows(); track row.id) {
          <tr>
            <td>{{ row.order_no }}</td>
            <td>{{ supplierName(row.supplier) }}</td>
            <td>{{ inventoryLabel(row.inventory) }}</td>
            <td>{{ row.qty }}</td>
            <td>{{ row.order_date }}</td>
            <td>{{ row.eta }}</td>
            <td>{{ row.status }}</td>
            <td class="actions">
              <button class="btn btn-small" (click)="onEdit(row)">Edit</button>
              <button class="btn btn-small" (click)="onReceive(row)">Receive</button>
              <button class="btn btn-small btn-danger" (click)="onDelete(row)">Delete</button>
            </td>
          </tr>
        }
        @if (!rows().length) {
          <tr>
            <td colspan="8" class="empty">No records.</td>
          </tr>
        }
      </tbody>
    </table>

    @if (showForm()) {
      <app-entity-form [fields]="fields()" [model]="selected()" (save)="onSave($event)" (cancel)="showForm.set(false)" />
    }

    @if (receivingOrder(); as order) {
      <div class="modal-backdrop">
        <form class="card form-card" [formGroup]="receiptForm" (ngSubmit)="submitReceipt(order)">
          <h2>Record Receipt - {{ order.order_no }}</h2>
          <label>
            Qty Received
            <input type="number" formControlName="qty_received" />
          </label>
          <label>
            Heat/Lot No
            <input type="text" formControlName="heat_lot_no" />
          </label>
          <label>
            Storage Bin
            <input type="text" formControlName="storage_bin" />
          </label>
          <label>
            <input type="checkbox" formControlName="cert_attached" />
            Cert Attached
          </label>
          <div class="form-actions">
            <button type="button" class="btn" (click)="receivingOrder.set(null)">Cancel</button>
            <button type="submit" class="btn btn-primary">Record Receipt</button>
          </div>
        </form>
      </div>
    }
  `,
})
export class SupplierOrdersComponent implements OnInit {
  private fb = inject(FormBuilder);
  private http = inject(HttpClient);
  private ordersApi = inject(EntityApiFactory).forResource<SupplierOrder>('supplier-orders');
  private suppliersApi = inject(EntityApiFactory).forResource<Supplier>('suppliers');
  private inventoryApi = inject(EntityApiFactory).forResource<Inventory>('inventory');
  private purchaseOrdersApi = inject(EntityApiFactory).forResource<PurchaseOrder>('purchase-orders');

  rows = signal<SupplierOrder[]>([]);
  suppliers = signal<Supplier[]>([]);
  inventories = signal<Inventory[]>([]);
  purchaseOrders = signal<PurchaseOrder[]>([]);

  showForm = signal(false);
  selected = signal<any>({});
  receivingOrder = signal<SupplierOrder | null>(null);

  fields = computed<FieldConfig[]>(() => [
    { key: 'order_no', label: 'Order No', type: 'text' },
    { key: 'supplier', label: 'Supplier', type: 'select', options: this.suppliers().map((s) => ({ value: s.id, label: s.name })) },
    {
      key: 'inventory',
      label: 'Inventory',
      type: 'select',
      options: this.inventories().map((i) => ({ value: i.id, label: `${i.description} (${i.unit})` })),
    },
    { key: 'qty', label: 'Qty', type: 'number' },
    {
      key: 'linked_po',
      label: 'Linked PO',
      type: 'select',
      options: this.purchaseOrders().map((p) => ({ value: p.id, label: p.po_number })),
    },
    { key: 'linked_drawing_no', label: 'Linked Drawing No', type: 'text' },
    { key: 'order_date', label: 'Order Date', type: 'date' },
    { key: 'eta', label: 'ETA', type: 'date' },
    { key: 'status', label: 'Status', type: 'select', options: STATUS_OPTIONS },
  ]);

  receiptForm: FormGroup = this.fb.group({
    qty_received: ['', Validators.required],
    heat_lot_no: ['', Validators.required],
    storage_bin: ['', Validators.required],
    cert_attached: [false],
  });

  ngOnInit(): void {
    this.suppliersApi.list().subscribe((suppliers) => this.suppliers.set(suppliers));
    this.inventoryApi.list().subscribe((inventories) => this.inventories.set(inventories));
    this.purchaseOrdersApi.list().subscribe((pos) => this.purchaseOrders.set(pos));
    this.load();
  }

  load(): void {
    this.ordersApi.list().subscribe((rows) => this.rows.set(rows));
  }

  supplierName(id: number): string {
    return this.suppliers().find((s) => s.id === id)?.name ?? String(id);
  }

  inventoryLabel(id: number): string {
    const inv = this.inventories().find((i) => i.id === id);
    return inv ? `${inv.description} (${inv.unit})` : String(id);
  }

  onAdd(): void {
    this.selected.set({});
    this.showForm.set(true);
  }

  onEdit(row: SupplierOrder): void {
    this.selected.set(row);
    this.showForm.set(true);
  }

  onDelete(row: SupplierOrder): void {
    if (!confirm('Delete this record?')) return;
    this.ordersApi.delete(row.id!).subscribe(() => this.load());
  }

  onSave(value: any): void {
    // receipts is read-only and never part of this form, so strip it before writing.
    const { receipts, ...payload } = value;
    const req = payload.id ? this.ordersApi.update(payload.id, payload) : this.ordersApi.create(payload);
    req.subscribe(() => {
      this.showForm.set(false);
      this.load();
    });
  }

  onReceive(row: SupplierOrder): void {
    this.receiptForm.reset({ qty_received: '', heat_lot_no: '', storage_bin: '', cert_attached: false });
    this.receivingOrder.set(row);
  }

  submitReceipt(order: SupplierOrder): void {
    if (this.receiptForm.invalid) return;
    this.http
      .post<Receipt>(`${environment.apiUrl}/supplier-orders/${order.id}/receipts/`, this.receiptForm.value)
      .subscribe(() => {
        this.receivingOrder.set(null);
        this.load();
      });
  }
}
