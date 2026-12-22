import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { EntityApiFactory } from '../core/entity-api.service';
import { EntityFormComponent, FieldConfig } from '../shared/entity-form.component';

interface WorkOrderLite {
  id: number;
}

interface Shipment {
  id?: number;
  work_order: number;
  shipment_no: string;
  qty: number;
  carrier: string;
  ship_date: string | null;
  eta: string | null;
  delivered_date: string | null;
  packing_slip: boolean;
  cert_of_conformance: boolean;
  status: 'ready_to_ship' | 'in_transit' | 'delivered';
}

const STATUS_OPTIONS = [
  { value: 'ready_to_ship', label: 'Ready to Ship' },
  { value: 'in_transit', label: 'In Transit' },
  { value: 'delivered', label: 'Delivered' },
];

@Component({
  selector: 'app-shipments',
  imports: [EntityFormComponent],
  template: `
    <h1>Shipments</h1>
    @if (formError()) {
      <p class="error">{{ formError() }}</p>
    }
    <div class="table-toolbar">
      <button class="btn btn-primary" (click)="onAdd()">+ Add</button>
    </div>
    <table class="table">
      <thead>
        <tr>
          <th>Shipment No</th>
          <th>Work Order</th>
          <th>Qty</th>
          <th>Status</th>
          <th>Carrier</th>
          <th>Ship Date</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        @for (row of rows(); track row.id) {
          <tr>
            <td>{{ row.shipment_no }}</td>
            <td>{{ workOrderLabel(row.work_order) }}</td>
            <td>{{ row.qty }}</td>
            <td [class.ok]="row.status === 'delivered'">{{ statusLabel(row.status) }}</td>
            <td>{{ row.carrier }}</td>
            <td>{{ row.ship_date }}</td>
            <td class="actions">
              <button class="btn btn-small" (click)="onEdit(row)">Edit</button>
              <button class="btn btn-small btn-danger" (click)="onDelete(row)">Delete</button>
            </td>
          </tr>
        }
        @if (!rows().length) {
          <tr>
            <td colspan="7" class="empty">No records.</td>
          </tr>
        }
      </tbody>
    </table>

    @if (showForm()) {
      <app-entity-form [fields]="fields()" [model]="selected()" (save)="onSave($event)" (cancel)="showForm.set(false)" />
    }
  `,
})
export class ShipmentsComponent implements OnInit {
  private shipmentsApi = inject(EntityApiFactory).forResource<Shipment>('shipments');
  private workOrdersApi = inject(EntityApiFactory).forResource<WorkOrderLite>('work-orders');

  rows = signal<Shipment[]>([]);
  workOrders = signal<WorkOrderLite[]>([]);
  workOrderOptions = computed(() => this.workOrders().map((w) => ({ value: w.id, label: `Work Order #${w.id}` })));

  showForm = signal(false);
  selected = signal<any>({});
  formError = signal('');

  fields = computed<FieldConfig[]>(() => [
    { key: 'work_order', label: 'Work Order', type: 'select', options: this.workOrderOptions() },
    { key: 'shipment_no', label: 'Shipment No', type: 'text' },
    { key: 'qty', label: 'Qty', type: 'number' },
    { key: 'carrier', label: 'Carrier', type: 'text' },
    { key: 'ship_date', label: 'Ship Date', type: 'date' },
    { key: 'eta', label: 'ETA', type: 'date' },
    { key: 'delivered_date', label: 'Delivered Date', type: 'date' },
    { key: 'packing_slip', label: 'Packing Slip', type: 'checkbox' },
    { key: 'cert_of_conformance', label: 'Certificate of Conformance', type: 'checkbox' },
    { key: 'status', label: 'Status', type: 'select', options: STATUS_OPTIONS },
  ]);

  ngOnInit(): void {
    this.workOrdersApi.list().subscribe((workOrders) => this.workOrders.set(workOrders));
    this.load();
  }

  load(): void {
    this.shipmentsApi.list().subscribe((rows) => this.rows.set(rows));
  }

  workOrderLabel(id: number): string {
    return this.workOrderOptions().find((o) => o.value === id)?.label ?? `Work Order #${id}`;
  }

  statusLabel(status: string): string {
    return STATUS_OPTIONS.find((o) => o.value === status)?.label ?? status;
  }

  onAdd(): void {
    this.formError.set('');
    this.selected.set({});
    this.showForm.set(true);
  }

  onEdit(row: Shipment): void {
    this.formError.set('');
    this.selected.set(row);
    this.showForm.set(true);
  }

  onDelete(row: Shipment): void {
    if (!confirm('Delete this record?')) return;
    this.shipmentsApi.delete(row.id!).subscribe(() => this.load());
  }

  onSave(value: any): void {
    this.formError.set('');
    const req = value.id ? this.shipmentsApi.update(value.id, value) : this.shipmentsApi.create(value);
    req.subscribe({
      next: () => {
        this.showForm.set(false);
        this.load();
      },
      error: (err) => this.formError.set(extractErrorMessage(err)),
    });
  }
}

function extractErrorMessage(err: any): string {
  const body = err?.error;
  if (!body) return 'Something went wrong.';
  if (typeof body === 'string') return body;
  if (body.detail) return body.detail;
  const firstKey = Object.keys(body)[0];
  const val = firstKey ? body[firstKey] : null;
  return Array.isArray(val) ? val[0] : String(val ?? 'Something went wrong.');
}
