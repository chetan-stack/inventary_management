import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../../environments/environment';

interface PortalInvoice {
  id: number;
  invoice_no: string;
  amount: string;
  due_date: string;
  status: 'pending' | 'paid';
}

function todayStr(): string {
  return new Date().toISOString().slice(0, 10);
}

@Component({
  selector: 'app-my-invoices',
  template: `
    <h1>My Invoices</h1>
    <table class="table">
      <thead>
        <tr>
          <th>Invoice No</th>
          <th>Amount</th>
          <th>Due Date</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        @for (row of rows(); track row.id) {
          <tr>
            <td>{{ row.invoice_no }}</td>
            <td>{{ row.amount }}</td>
            <td>{{ row.due_date }}</td>
            <td [class.ok]="row.status === 'paid'" [class.bad]="isOverdue(row)">
              {{ row.status === 'paid' ? 'Paid' : isOverdue(row) ? 'Overdue' : 'Pending' }}
            </td>
          </tr>
        }
        @if (!rows().length) {
          <tr>
            <td colspan="4" class="empty">No records.</td>
          </tr>
        }
      </tbody>
    </table>
  `,
})
export class MyInvoicesComponent implements OnInit {
  private http = inject(HttpClient);

  rows = signal<PortalInvoice[]>([]);

  ngOnInit(): void {
    this.http.get<PortalInvoice[]>(`${environment.apiUrl}/portal/invoices/`).subscribe((rows) => this.rows.set(rows));
  }

  isOverdue(row: PortalInvoice): boolean {
    return row.status === 'pending' && row.due_date < todayStr();
  }
}
