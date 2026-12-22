import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../environments/environment';

interface ShopFloorCard {
  work_order_id: number;
  po_number: string;
  drawing_no: string;
  qty: number;
  work_center: string | null;
  due_date: string;
}

interface ShopFloorStage {
  stage: string;
  label: string;
  cards: ShopFloorCard[];
}

interface WorkCenterLoad {
  work_center: string;
  open_jobs: number;
  hours_left: string;
  status: 'Running' | 'Idle';
}

interface ShopFloorBoard {
  stages: ShopFloorStage[];
  work_center_load: WorkCenterLoad[];
}

@Component({
  selector: 'app-shop-floor',
  template: `
    <h1>Shop Floor</h1>
    <div class="board">
      @for (stage of board().stages; track stage.stage) {
        <div class="card board-col">
          <h2>{{ stage.label }}</h2>
          @for (c of stage.cards; track c.work_order_id) {
            <div class="card board-item">
              <strong>{{ c.po_number }} / {{ c.drawing_no }}</strong>
              <div>Qty {{ c.qty }}</div>
              <div>{{ c.work_center ?? '-' }}</div>
              <div>Due {{ c.due_date }}</div>
            </div>
          }
          @if (!stage.cards.length) {
            <p class="empty">No jobs.</p>
          }
        </div>
      }
    </div>

    <h2>Work Center Load</h2>
    <table class="table">
      <thead>
        <tr>
          <th>Work Center</th>
          <th>Open Jobs</th>
          <th>Hours Left</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        @for (wc of board().work_center_load; track wc.work_center) {
          <tr>
            <td>{{ wc.work_center }}</td>
            <td>{{ wc.open_jobs }}</td>
            <td>{{ wc.hours_left }}</td>
            <td [class.ok]="wc.status === 'Running'">{{ wc.status }}</td>
          </tr>
        }
        @if (!board().work_center_load.length) {
          <tr>
            <td colspan="4" class="empty">No records.</td>
          </tr>
        }
      </tbody>
    </table>
  `,
  styles: [
    `
      .board {
        display: flex;
        gap: 12px;
        overflow-x: auto;
        margin-bottom: 20px;
      }
      .board-col {
        min-width: 220px;
        flex: 1;
      }
      .board-item {
        margin-top: 8px;
        padding: 10px 12px;
        font-size: 13px;
      }
    `,
  ],
})
export class ShopFloorComponent implements OnInit {
  private http = inject(HttpClient);

  board = signal<ShopFloorBoard>({ stages: [], work_center_load: [] });

  ngOnInit(): void {
    this.http.get<ShopFloorBoard>(`${environment.apiUrl}/shop-floor/`).subscribe((res) => this.board.set(res));
  }
}
