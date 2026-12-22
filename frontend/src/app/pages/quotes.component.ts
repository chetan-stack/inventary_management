import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormBuilder, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { EntityApiFactory } from '../core/entity-api.service';
import { EntityFormComponent, FieldConfig } from '../shared/entity-form.component';
import { environment } from '../../environments/environment';

interface CustomerLite {
  id: number;
  name: string;
}

interface Quote {
  id?: number;
  quote_no: string;
  customer: number;
  part_description: string;
  quantity: number;
  price: string;
  status: 'pending' | 'approved' | 'rejected' | 'converted';
  converted_po: number | null;
}

@Component({
  selector: 'app-quotes',
  imports: [EntityFormComponent, ReactiveFormsModule],
  template: `
    <h1>Quotes</h1>
    @if (formError()) {
      <p class="error">{{ formError() }}</p>
    }
    <div class="table-toolbar">
      <button class="btn btn-primary" (click)="onAdd()">+ Add</button>
    </div>
    <table class="table">
      <thead>
        <tr>
          <th>Quote No</th>
          <th>Customer</th>
          <th>Part Description</th>
          <th>Qty</th>
          <th>Price</th>
          <th>Status</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        @for (row of rows(); track row.id) {
          <tr>
            <td>{{ row.quote_no }}</td>
            <td>{{ customerLabel(row.customer) }}</td>
            <td>{{ row.part_description }}</td>
            <td>{{ row.quantity }}</td>
            <td>{{ row.price }}</td>
            <td [class.ok]="row.status === 'approved' || row.status === 'converted'" [class.bad]="row.status === 'rejected'">
              {{ row.status }}
            </td>
            <td class="actions">
              <button class="btn btn-small" (click)="onEdit(row)">Edit</button>
              @if (row.status !== 'converted') {
                <button class="btn btn-small" (click)="onConvert(row)">Convert to PO</button>
              }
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

    @if (converting(); as quote) {
      <div class="modal-backdrop">
        <form class="card form-card" [formGroup]="convertForm" (ngSubmit)="submitConvert(quote)">
          <h2>Convert {{ quote.quote_no }} to PO</h2>
          <label>
            PO Number
            <input type="text" formControlName="po_number" />
          </label>
          <label>
            Due Date
            <input type="date" formControlName="due_date" />
          </label>
          @if (convertError()) {
            <p class="error">{{ convertError() }}</p>
          }
          <div class="form-actions">
            <button type="button" class="btn" (click)="converting.set(null)">Cancel</button>
            <button type="submit" class="btn btn-primary">Convert</button>
          </div>
        </form>
      </div>
    }
  `,
})
export class QuotesComponent implements OnInit {
  private fb = inject(FormBuilder);
  private http = inject(HttpClient);
  private quotesApi = inject(EntityApiFactory).forResource<Quote>('quotes');
  private customersApi = inject(EntityApiFactory).forResource<CustomerLite>('customers');

  rows = signal<Quote[]>([]);
  customers = signal<CustomerLite[]>([]);
  customerOptions = computed(() => this.customers().map((c) => ({ value: c.id, label: c.name })));

  showForm = signal(false);
  selected = signal<any>({});
  formError = signal('');

  converting = signal<Quote | null>(null);
  convertError = signal('');
  convertForm: FormGroup = this.fb.group({
    po_number: [''],
    due_date: [''],
  });

  fields = computed<FieldConfig[]>(() => [
    { key: 'quote_no', label: 'Quote No', type: 'text' },
    { key: 'customer', label: 'Customer', type: 'select', options: this.customerOptions() },
    { key: 'part_description', label: 'Part Description', type: 'text' },
    { key: 'quantity', label: 'Qty', type: 'number' },
    { key: 'price', label: 'Price', type: 'number' },
  ]);

  ngOnInit(): void {
    this.customersApi.list().subscribe((customers) => this.customers.set(customers));
    this.load();
  }

  load(): void {
    this.quotesApi.list().subscribe((rows) => this.rows.set(rows));
  }

  customerLabel(id: number): string {
    return this.customerOptions().find((o) => o.value === id)?.label ?? String(id);
  }

  onAdd(): void {
    this.formError.set('');
    this.selected.set({});
    this.showForm.set(true);
  }

  onEdit(row: Quote): void {
    this.formError.set('');
    this.selected.set(row);
    this.showForm.set(true);
  }

  onDelete(row: Quote): void {
    if (!confirm('Delete this record?')) return;
    this.quotesApi.delete(row.id!).subscribe(() => this.load());
  }

  onSave(value: any): void {
    this.formError.set('');
    // status and converted_po are read-only and never part of this form, so strip them before writing.
    const { status, converted_po, ...payload } = value;
    const req = payload.id ? this.quotesApi.update(payload.id, payload) : this.quotesApi.create(payload);
    req.subscribe({
      next: () => {
        this.showForm.set(false);
        this.load();
      },
      error: (err) => this.formError.set(extractErrorMessage(err)),
    });
  }

  onConvert(row: Quote): void {
    this.convertError.set('');
    this.convertForm.reset({ po_number: '', due_date: '' });
    this.converting.set(row);
  }

  submitConvert(quote: Quote): void {
    this.convertError.set('');
    this.http.post(`${environment.apiUrl}/quotes/${quote.id}/convert/`, this.convertForm.value).subscribe({
      next: () => {
        this.converting.set(null);
        this.load();
      },
      error: (err) => this.convertError.set(extractErrorMessage(err)),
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
