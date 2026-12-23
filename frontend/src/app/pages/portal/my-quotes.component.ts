import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { environment } from '../../../environments/environment';

interface PortalQuote {
  id: number;
  quote_no: string;
  part_description: string;
  quantity: number;
  price: string;
  status: 'pending' | 'approved' | 'rejected' | 'converted';
}

@Component({
  selector: 'app-my-quotes',
  imports: [ReactiveFormsModule],
  template: `
    <div class="table-toolbar">
      <h1>My Quotes</h1>
      <button type="button" class="btn btn-primary" (click)="showRequestForm.set(true)">+ Request a Quote</button>
    </div>
    @if (actionError()) {
      <p class="error">{{ actionError() }}</p>
    }

    @if (showRequestForm()) {
      <div class="modal-backdrop">
        <form class="card form-card" [formGroup]="requestForm" (ngSubmit)="onSubmitRequest()">
          <h2>Request a Quote</h2>
          <label>
            Part Description
            <input type="text" formControlName="part_description" />
          </label>
          <label>
            Quantity
            <input type="number" formControlName="quantity" />
          </label>
          @if (requestError()) {
            <p class="error">{{ requestError() }}</p>
          }
          <div class="form-actions">
            <button type="button" class="btn" (click)="showRequestForm.set(false)">Cancel</button>
            <button type="submit" class="btn btn-primary" [disabled]="requestForm.invalid">Submit</button>
          </div>
        </form>
      </div>
    }

    <table class="table">
      <thead>
        <tr>
          <th>Quote No</th>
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
            <td>{{ row.part_description }}</td>
            <td>{{ row.quantity }}</td>
            <td>{{ row.price }}</td>
            <td [class.ok]="row.status === 'approved' || row.status === 'converted'" [class.bad]="row.status === 'rejected'">
              {{ row.status }}
            </td>
            <td class="actions">
              @if (row.status === 'pending') {
                <button class="btn btn-small" (click)="onAccept(row)">Accept</button>
                <button class="btn btn-small btn-danger" (click)="onReject(row)">Reject</button>
              }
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
  `,
})
export class MyQuotesComponent implements OnInit {
  private http = inject(HttpClient);
  private fb = inject(FormBuilder);

  rows = signal<PortalQuote[]>([]);
  actionError = signal('');
  showRequestForm = signal(false);
  requestError = signal('');

  requestForm = this.fb.nonNullable.group({
    part_description: ['', Validators.required],
    quantity: [1, [Validators.required, Validators.min(1)]],
  });

  ngOnInit(): void {
    this.load();
  }

  onSubmitRequest(): void {
    if (this.requestForm.invalid) return;
    this.requestError.set('');
    this.http.post(`${environment.apiUrl}/portal/quotes/request/`, this.requestForm.getRawValue()).subscribe({
      next: () => {
        this.showRequestForm.set(false);
        this.requestForm.reset({ part_description: '', quantity: 1 });
        this.load();
      },
      error: (err) => this.requestError.set(extractErrorMessage(err)),
    });
  }

  load(): void {
    this.http.get<PortalQuote[]>(`${environment.apiUrl}/portal/quotes/`).subscribe((rows) => this.rows.set(rows));
  }

  onAccept(row: PortalQuote): void {
    this.runAction(row, 'accept');
  }

  onReject(row: PortalQuote): void {
    this.runAction(row, 'reject');
  }

  private runAction(row: PortalQuote, action: 'accept' | 'reject'): void {
    this.actionError.set('');
    this.http.post(`${environment.apiUrl}/portal/quotes/${row.id}/${action}/`, {}).subscribe({
      next: () => this.load(),
      error: (err) => this.actionError.set(extractErrorMessage(err)),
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
