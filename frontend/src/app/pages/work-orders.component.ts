import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormBuilder, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { EntityApiFactory } from '../core/entity-api.service';
import { EntityFormComponent, FieldConfig } from '../shared/entity-form.component';
import { environment } from '../../environments/environment';

interface POLineLite {
  id: number;
  drawing_no: string;
}

interface PurchaseOrderLite {
  id: number;
  po_number: string;
  lines: POLineLite[];
}

interface WorkCenter {
  id: number;
  code: string;
  name: string;
}

interface JobMove {
  id?: number;
  from_stage: string | null;
  to_stage: string;
  qty: number;
  work_center: number | null;
  operator: number | null;
  moved_at?: string;
}

interface OutsideProcessJob {
  id?: number;
  work_order: number;
  vendor: number;
  process: string;
  sent_date: string;
  return_date: string | null;
  status: 'pending' | 'returned';
}

interface WorkOrder {
  id?: number;
  po_line: number;
  due_date: string;
  work_center: number | null;
  scheduled_date: string | null;
  priority: 'low' | 'normal' | 'high';
  moves: JobMove[];
  outside_process_jobs: OutsideProcessJob[];
}

const PRIORITY_OPTIONS: { value: WorkOrder['priority']; label: string }[] = [
  { value: 'low', label: 'Low' },
  { value: 'normal', label: 'Normal' },
  { value: 'high', label: 'High' },
];

const STAGE_OPTIONS: { value: string; label: string }[] = [
  { value: 'material_ordered', label: 'Material Ordered' },
  { value: 'inventory_ready', label: 'Inventory (Ready)' },
  { value: 'machining', label: 'Machining' },
  { value: 'fabrication', label: 'Fabrication' },
  { value: 'complete', label: 'Complete (To Deliver)' },
];

@Component({
  selector: 'app-work-orders',
  imports: [EntityFormComponent, ReactiveFormsModule],
  template: `
    <h1>Work Orders</h1>
    <div class="table-toolbar">
      <button class="btn btn-primary" (click)="onAdd()">+ Add</button>
    </div>
    <table class="table">
      <thead>
        <tr>
          <th>PO Line</th>
          <th>Due Date</th>
          <th>Work Center</th>
          <th>Scheduled Date</th>
          <th>Priority</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        @for (row of rows(); track row.id) {
          <tr>
            <td>{{ poLineLabel(row.po_line) }}</td>
            <td>{{ row.due_date }}</td>
            <td>{{ workCenterLabel(row.work_center) }}</td>
            <td>{{ row.scheduled_date }}</td>
            <td>{{ row.priority }}</td>
            <td class="actions">
              <button class="btn btn-small" (click)="onEdit(row)">Edit</button>
              <button class="btn btn-small" (click)="onRecordMove(row)">Record Move</button>
              <button class="btn btn-small btn-danger" (click)="onDelete(row)">Delete</button>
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

    @if (showForm()) {
      <app-entity-form [fields]="fields()" [model]="selected()" (save)="onSave($event)" (cancel)="showForm.set(false)" />
    }

    @if (movingOrder(); as order) {
      <div class="modal-backdrop">
        <form class="card form-card" [formGroup]="moveForm" (ngSubmit)="submitMove(order)">
          <h2>Record Move - {{ poLineLabel(order.po_line) }}</h2>
          <label>
            From Stage
            <select formControlName="from_stage">
              <option [ngValue]="null">-- none (first move) --</option>
              @for (opt of stageOptions; track opt.value) {
                <option [ngValue]="opt.value">{{ opt.label }}</option>
              }
            </select>
          </label>
          <label>
            To Stage
            <select formControlName="to_stage">
              @for (opt of stageOptions; track opt.value) {
                <option [ngValue]="opt.value">{{ opt.label }}</option>
              }
            </select>
          </label>
          <label>
            Qty
            <input type="number" formControlName="qty" />
          </label>
          <label>
            Work Center
            <select formControlName="work_center">
              <option [ngValue]="null">-- none --</option>
              @for (opt of workCenterOptions(); track opt.value) {
                <option [ngValue]="opt.value">{{ opt.label }}</option>
              }
            </select>
          </label>
          <label>
            Operator (user id)
            <input type="number" formControlName="operator" />
          </label>
          @if (moveError()) {
            <p class="error">{{ moveError() }}</p>
          }
          <div class="form-actions">
            <button type="button" class="btn" (click)="movingOrder.set(null)">Cancel</button>
            <button type="submit" class="btn btn-primary">Record Move</button>
          </div>
        </form>
      </div>
    }
  `,
})
export class WorkOrdersComponent implements OnInit {
  private fb = inject(FormBuilder);
  private http = inject(HttpClient);
  private workOrdersApi = inject(EntityApiFactory).forResource<WorkOrder>('work-orders');
  private purchaseOrdersApi = inject(EntityApiFactory).forResource<PurchaseOrderLite>('purchase-orders');
  private workCentersApi = inject(EntityApiFactory).forResource<WorkCenter>('work-centers');

  stageOptions = STAGE_OPTIONS;

  rows = signal<WorkOrder[]>([]);
  purchaseOrders = signal<PurchaseOrderLite[]>([]);
  workCenters = signal<WorkCenter[]>([]);
  workCenterOptions = computed(() => this.workCenters().map((w) => ({ value: w.id, label: `${w.code} - ${w.name}` })));

  showForm = signal(false);
  selected = signal<any>({});
  movingOrder = signal<WorkOrder | null>(null);
  moveError = signal('');

  fields = computed<FieldConfig[]>(() => [
    { key: 'po_line', label: 'PO Line', type: 'select', options: this.poLineOptions() },
    { key: 'due_date', label: 'Due Date', type: 'date' },
    { key: 'work_center', label: 'Work Center', type: 'select', options: this.workCenterOptions() },
    { key: 'scheduled_date', label: 'Scheduled Date', type: 'date' },
    { key: 'priority', label: 'Priority', type: 'select', options: PRIORITY_OPTIONS },
  ]);

  poLineOptions = computed(() =>
    this.purchaseOrders().flatMap((po) => po.lines.map((line) => ({ value: line.id, label: `${po.po_number} / ${line.drawing_no}` }))),
  );

  moveForm: FormGroup = this.fb.group({
    from_stage: [null as string | null],
    to_stage: [STAGE_OPTIONS[0].value],
    qty: [1],
    work_center: [null as number | null],
    operator: [null as number | null],
  });

  ngOnInit(): void {
    this.purchaseOrdersApi.list().subscribe((pos) => this.purchaseOrders.set(pos));
    this.workCentersApi.list().subscribe((wcs) => this.workCenters.set(wcs));
    this.load();
  }

  load(): void {
    this.workOrdersApi.list().subscribe((rows) => this.rows.set(rows));
  }

  poLineLabel(id: number): string {
    return this.poLineOptions().find((o) => o.value === id)?.label ?? String(id);
  }

  workCenterLabel(id: number | null): string {
    if (id == null) return '';
    return this.workCenterOptions().find((o) => o.value === id)?.label ?? String(id);
  }

  onAdd(): void {
    this.selected.set({});
    this.showForm.set(true);
  }

  onEdit(row: WorkOrder): void {
    this.selected.set(row);
    this.showForm.set(true);
  }

  onDelete(row: WorkOrder): void {
    if (!confirm('Delete this record?')) return;
    this.workOrdersApi.delete(row.id!).subscribe(() => this.load());
  }

  onSave(value: any): void {
    // moves and outside_process_jobs are read-only and never part of this form, so strip them before writing.
    const { moves, outside_process_jobs, ...payload } = value;
    const req = payload.id ? this.workOrdersApi.update(payload.id, payload) : this.workOrdersApi.create(payload);
    req.subscribe(() => {
      this.showForm.set(false);
      this.load();
    });
  }

  onRecordMove(row: WorkOrder): void {
    this.moveError.set('');
    this.moveForm.reset({ from_stage: null, to_stage: STAGE_OPTIONS[0].value, qty: 1, work_center: null, operator: null });
    this.movingOrder.set(row);
  }

  submitMove(order: WorkOrder): void {
    if (this.moveForm.invalid) return;
    this.moveError.set('');
    this.http.post<JobMove>(`${environment.apiUrl}/work-orders/${order.id}/moves/`, this.moveForm.value).subscribe({
      next: () => {
        this.movingOrder.set(null);
        this.load();
      },
      error: (err) => this.moveError.set(extractErrorMessage(err)),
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
