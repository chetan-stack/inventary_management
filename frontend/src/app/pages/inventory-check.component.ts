import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../environments/environment';

interface InventoryCheckSummary {
  po_number: string;
  ok: number;
  on_order: number;
  order_now: number;
}

interface InventoryCheckRow {
  po_number: string;
  drawing_no: string;
  item_type: 'raw_material' | 'purchased_component';
  item: string;
  unit: string;
  required: string;
  on_hand: string;
  on_order: string;
  short: string;
  status: 'OK' | 'ON ORDER' | 'ORDER NOW';
}

interface InventoryCheckResponse {
  summary: InventoryCheckSummary[];
  rows: InventoryCheckRow[];
}

@Component({
  selector: 'app-inventory-check',
  template: `
    <h1>Inventory Check</h1>
    <div class="cards">
      @for (s of summary(); track s.po_number) {
        <div class="card stat-card">
          <div class="stat-value">{{ s.ok }} / {{ s.on_order }} / {{ s.order_now }}</div>
          <div class="stat-label">{{ s.po_number }} (OK / On Order / Order Now)</div>
        </div>
      }
    </div>
    <table class="table">
      <thead>
        <tr>
          <th>PO</th>
          <th>Drawing</th>
          <th>Type</th>
          <th>Item</th>
          <th>Required</th>
          <th>On Hand</th>
          <th>On Order</th>
          <th>Short</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        @for (row of rows(); track $index) {
          <tr>
            <td>{{ row.po_number }}</td>
            <td>{{ row.drawing_no }}</td>
            <td>{{ row.item_type }}</td>
            <td>{{ row.item }}</td>
            <td>{{ row.required }} {{ row.unit }}</td>
            <td>{{ row.on_hand }}</td>
            <td>{{ row.on_order }}</td>
            <td>{{ row.short }}</td>
            <td [class.ok]="row.status === 'OK'" [class.bad]="row.status === 'ORDER NOW'">{{ row.status }}</td>
          </tr>
        }
        @if (!rows().length) {
          <tr>
            <td colspan="9" class="empty">No records.</td>
          </tr>
        }
      </tbody>
    </table>
  `,
})
export class InventoryCheckComponent implements OnInit {
  private http = inject(HttpClient);

  summary = signal<InventoryCheckSummary[]>([]);
  rows = signal<InventoryCheckRow[]>([]);

  ngOnInit(): void {
    this.http.get<InventoryCheckResponse>(`${environment.apiUrl}/inventory-check/`).subscribe((res) => {
      this.summary.set(res.summary);
      this.rows.set(res.rows);
    });
  }
}
