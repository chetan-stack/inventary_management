import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormBuilder, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { EntityApiFactory } from '../core/entity-api.service';
import { EntityFormComponent, FieldConfig } from '../shared/entity-form.component';
import { environment } from '../../environments/environment';

interface ShipmentLite {
  id: number;
  shipment_no: string;
}

interface Payment {
  id?: number;
  amount: string;
  paid_at: string;
  method: string;
  recorded_by?: number | null;
  created_at?: string;
}

interface Invoice {
  id?: number;
  invoice_no: string;
  shipment: number;
  customer?: number;
  amount: string;
  due_date: string;
  status: 'pending' | 'paid';
  payments: Payment[];
}

function todayStr(): string {
  return new Date().toISOString().slice(0, 10);
}

@Component({
  selector: 'app-invoices',
  imports: [EntityFormComponent, ReactiveFormsModule],
  template: `
    <h1>Invoices</h1>
    @if (formError()) {
      <p class="error">{{ formError() }}</p>
    }
    <div class="table-toolbar">
      <button class="btn btn-primary" (click)="onAdd()">+ Add</button>
    </div>
    <table class="table">
      <thead>
        <tr>
          <th>Invoice No</th>
          <th>Shipment</th>
          <th>Amount</th>
          <th>Due Date</th>
          <th>Status</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        @for (row of rows(); track row.id) {
          <tr>
            <td>{{ row.invoice_no }}</td>
            <td>{{ shipmentLabel(row.shipment) }}</td>
            <td>{{ row.amount }}</td>
            <td>{{ row.due_date }}</td>
            <td [class.ok]="row.status === 'paid'" [class.bad]="isOverdue(row)">
              {{ row.status === 'paid' ? 'Paid' : isOverdue(row) ? 'Overdue' : 'Pending' }}
            </td>
            <td class="actions">
              <button class="btn btn-small" (click)="onEdit(row)">Edit</button>
              @if (row.status !== 'paid') {
                <button class="btn btn-small" (click)="onRecordPayment(row)">Record Payment</button>
              }
              <button class="btn btn-small btn-danger" (click)="onDelete(row)">Delete</button>
            </td>
          </tr>
        }
        @if (!rows().length) {
          <tr>
            <td colspan="6" class="empty">No records.</td>
          </tr>
        }
      </tbody>
    </table>

    @if (showForm()) {
      <app-entity-form [fields]="fields()" [model]="selected()" (save)="onSave($event)" (cancel)="showForm.set(false)" />
    }

    @if (paying(); as invoice) {
      <div class="modal-backdrop">
        <form class="card form-card" [formGroup]="payForm" (ngSubmit)="submitPayment(invoice)">
          <h2>Record Payment for {{ invoice.invoice_no }}</h2>
          <label>
            Amount
            <input type="number" step="0.01" formControlName="amount" />
          </label>
          <label>
            Paid At
            <input type="date" formControlName="paid_at" />
          </label>
          <label>
            Method
            <input type="text" formControlName="method" />
          </label>
          @if (payError()) {
            <p class="error">{{ payError() }}</p>
          }
          <div class="form-actions">
            <button type="button" class="btn" (click)="paying.set(null)">Cancel</button>
            <button type="submit" class="btn btn-primary">Record</button>
          </div>
        </form>
      </div>
    }
  `,
})
export class InvoicesComponent implements OnInit {
  private fb = inject(FormBuilder);
  private http = inject(HttpClient);
  private invoicesApi = inject(EntityApiFactory).forResource<Invoice>('invoices');
  private shipmentsApi = inject(EntityApiFactory).forResource<ShipmentLite>('shipments');

  rows = signal<Invoice[]>([]);
  shipments = signal<ShipmentLite[]>([]);
  shipmentOptions = computed(() => this.shipments().map((s) => ({ value: s.id, label: s.shipment_no })));

  showForm = signal(false);
  selected = signal<any>({});
  formError = signal('');

  paying = signal<Invoice | null>(null);
  payError = signal('');
  payForm: FormGroup = this.fb.group({
    amount: [''],
    paid_at: [''],
    method: [''],
  });

  fields = computed<FieldConfig[]>(() => [
    { key: 'shipment', label: 'Shipment', type: 'select', options: this.shipmentOptions() },
    { key: 'invoice_no', label: 'Invoice No', type: 'text' },
    { key: 'amount', label: 'Amount', type: 'number' },
    { key: 'due_date', label: 'Due Date', type: 'date' },
  ]);

  ngOnInit(): void {
    this.shipmentsApi.list().subscribe((shipments) => this.shipments.set(shipments));
    this.load();
  }

  load(): void {
    this.invoicesApi.list().subscribe((rows) => this.rows.set(rows));
  }

  shipmentLabel(id: number): string {
    return this.shipmentOptions().find((o) => o.value === id)?.label ?? `Shipment #${id}`;
  }

  isOverdue(row: Invoice): boolean {
    return row.status === 'pending' && row.due_date < todayStr();
  }

  onAdd(): void {
    this.formError.set('');
    this.selected.set({});
    this.showForm.set(true);
  }

  onEdit(row: Invoice): void {
    this.formError.set('');
    this.selected.set(row);
    this.showForm.set(true);
  }

  onDelete(row: Invoice): void {
    if (!confirm('Delete this record?')) return;
    this.invoicesApi.delete(row.id!).subscribe(() => this.load());
  }

  onSave(value: any): void {
    this.formError.set('');
    // customer, status and payments are read-only and never part of this form, so strip them before writing.
    const { customer, status, payments, ...payload } = value;
    const req = payload.id ? this.invoicesApi.update(payload.id, payload) : this.invoicesApi.create(payload);
    req.subscribe({
      next: () => {
        this.showForm.set(false);
        this.load();
      },
      error: (err) => this.formError.set(extractErrorMessage(err)),
    });
  }

  onRecordPayment(row: Invoice): void {
    this.payError.set('');
    this.payForm.reset({ amount: '', paid_at: '', method: '' });
    this.paying.set(row);
  }

  submitPayment(invoice: Invoice): void {
    this.payError.set('');
    this.http.post(`${environment.apiUrl}/invoices/${invoice.id}/payments/`, this.payForm.value).subscribe({
      next: () => {
        this.paying.set(null);
        this.load();
      },
      error: (err) => this.payError.set(extractErrorMessage(err)),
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
