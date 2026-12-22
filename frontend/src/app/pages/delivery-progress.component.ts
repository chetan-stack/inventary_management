import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../environments/environment';

interface DeliveryProgressRow {
  po_number: string;
  delivered: number;
  ready: number;
  in_shop: number;
  awaiting: number;
}

interface DeliveryProgressResponse {
  rows: DeliveryProgressRow[];
}

@Component({
  selector: 'app-delivery-progress',
  template: `
    <h1>Delivery Progress</h1>
    <table class="table">
      <thead>
        <tr>
          <th>PO Number</th>
          <th>Delivered</th>
          <th>Ready</th>
          <th>In Shop</th>
          <th>Awaiting</th>
        </tr>
      </thead>
      <tbody>
        @for (row of rows(); track row.po_number) {
          <tr>
            <td>{{ row.po_number }}</td>
            <td>{{ row.delivered }}</td>
            <td>{{ row.ready }}</td>
            <td>{{ row.in_shop }}</td>
            <td>{{ row.awaiting }}</td>
          </tr>
        }
        @if (!rows().length) {
          <tr>
            <td colspan="5" class="empty">No records.</td>
          </tr>
        }
      </tbody>
    </table>
  `,
})
export class DeliveryProgressComponent implements OnInit {
  private http = inject(HttpClient);

  rows = signal<DeliveryProgressRow[]>([]);

  ngOnInit(): void {
    this.http.get<DeliveryProgressResponse>(`${environment.apiUrl}/delivery-progress/`).subscribe((res) => {
      this.rows.set(res.rows);
    });
  }
}
