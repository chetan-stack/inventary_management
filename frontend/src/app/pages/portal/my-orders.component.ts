import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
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
  template: `
    <h1>My Orders</h1>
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

  orders = signal<PortalPurchaseOrder[]>([]);

  ngOnInit(): void {
    this.http.get<PortalPurchaseOrder[]>(`${environment.apiUrl}/portal/orders/`).subscribe((rows) => this.orders.set(rows));
  }
}
