import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../../environments/environment';

interface PortalShipment {
  id: number;
  shipment_no: string;
  qty: number;
  carrier: string;
  ship_date: string | null;
  eta: string | null;
  delivered_date: string | null;
  status: 'ready_to_ship' | 'in_transit' | 'delivered';
}

@Component({
  selector: 'app-my-shipments',
  template: `
    <h1>My Shipments</h1>
    <table class="table">
      <thead>
        <tr>
          <th>Shipment No</th>
          <th>Qty</th>
          <th>Carrier</th>
          <th>Ship Date</th>
          <th>ETA</th>
          <th>Delivered</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        @for (row of rows(); track row.id) {
          <tr>
            <td>{{ row.shipment_no }}</td>
            <td>{{ row.qty }}</td>
            <td>{{ row.carrier }}</td>
            <td>{{ row.ship_date ?? '-' }}</td>
            <td>{{ row.eta ?? '-' }}</td>
            <td>{{ row.delivered_date ?? '-' }}</td>
            <td [class.ok]="row.status === 'delivered'">{{ row.status }}</td>
          </tr>
        }
        @if (!rows().length) {
          <tr>
            <td colspan="7" class="empty">No records.</td>
          </tr>
        }
      </tbody>
    </table>
  `,
})
export class MyShipmentsComponent implements OnInit {
  private http = inject(HttpClient);

  rows = signal<PortalShipment[]>([]);

  ngOnInit(): void {
    this.http.get<PortalShipment[]>(`${environment.apiUrl}/portal/shipments/`).subscribe((rows) => this.rows.set(rows));
  }
}
