import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { environment } from '../../../environments/environment';

interface PortalPOLine {
  drawing_no: string;
  rev: string;
  description: string;
  qty: number;
}

interface PortalPurchaseOrder {
  id: number;
  po_number: string;
  po_date: string;
  due_date: string;
  status: 'new' | 'po_received' | 'drawings_loaded' | 'inventory_checked' | 'material_ordered' | 'in_production' | 'delivered';
  lines: PortalPOLine[];
}

@Component({
  selector: 'app-my-orders',
  imports: [ReactiveFormsModule],
  template: `
    <div class="table-toolbar">
      <h1>My Orders</h1>
      <button type="button" class="btn btn-primary" (click)="showSubmitForm.set(true)">+ Submit PO</button>
    </div>

    @if (showSubmitForm()) {
      <div class="modal-backdrop">
        <form class="card form-card" [formGroup]="submitForm" (ngSubmit)="onSubmitPo()">
          <h2>Submit PO</h2>
          <label>
            PO Number
            <input type="text" formControlName="po_number" />
          </label>
          <label>
            Due Date
            <input type="date" formControlName="due_date" />
          </label>
          <label>
            Notes
            <textarea formControlName="notes" rows="2"></textarea>
          </label>
          @if (submitError()) {
            <p class="error">{{ submitError() }}</p>
          }
          <div class="form-actions">
            <button type="button" class="btn" (click)="showSubmitForm.set(false)">Cancel</button>
            <button type="submit" class="btn btn-primary" [disabled]="submitForm.invalid">Submit</button>
          </div>
        </form>
      </div>
    }

    @for (po of orders(); track po.id) {
      <div class="card">
        <h2>{{ po.po_number }}</h2>
        <p>
          PO Date: {{ po.po_date }} &nbsp; Due: {{ po.due_date }} &nbsp;
          Status: <strong>{{ po.status }}</strong>
        </p>
        <table class="table">
          <thead>
            <tr>
              <th>Drawing No</th>
              <th>Rev</th>
              <th>Description</th>
              <th>Qty</th>
            </tr>
          </thead>
          <tbody>
            @for (line of po.lines; track $index) {
              <tr>
                <td>{{ line.drawing_no }}</td>
                <td>{{ line.rev }}</td>
                <td>{{ line.description }}</td>
                <td>{{ line.qty }}</td>
              </tr>
            }
            @if (!po.lines.length) {
              <tr>
                <td colspan="4" class="empty">No lines yet — the shop will add drawings and BOM after review.</td>
              </tr>
            }
          </tbody>
        </table>
      </div>
    }
    @if (!orders().length) {
      <p class="empty">No orders.</p>
    }
  `,
})
export class MyOrdersComponent implements OnInit {
  private http = inject(HttpClient);
  private fb = inject(FormBuilder);

  orders = signal<PortalPurchaseOrder[]>([]);
  showSubmitForm = signal(false);
  submitError = signal('');

  submitForm = this.fb.nonNullable.group({
    po_number: ['', Validators.required],
    due_date: ['', Validators.required],
    notes: [''],
  });

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.http.get<PortalPurchaseOrder[]>(`${environment.apiUrl}/portal/orders/`).subscribe((rows) => this.orders.set(rows));
  }

  onSubmitPo(): void {
    if (this.submitForm.invalid) return;
    this.submitError.set('');
    this.http.post(`${environment.apiUrl}/portal/orders/submit/`, this.submitForm.getRawValue()).subscribe({
      next: () => {
        this.showSubmitForm.set(false);
        this.submitForm.reset({ po_number: '', due_date: '', notes: '' });
        this.load();
      },
      error: (err) => this.submitError.set(extractErrorMessage(err)),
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
