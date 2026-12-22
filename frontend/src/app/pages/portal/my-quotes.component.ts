import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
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
  template: `
    <h1>My Quotes</h1>
    @if (actionError()) {
      <p class="error">{{ actionError() }}</p>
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

  rows = signal<PortalQuote[]>([]);
  actionError = signal('');

  ngOnInit(): void {
    this.load();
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
