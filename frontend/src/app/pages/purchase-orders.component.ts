import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormArray, FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { EntityApiFactory } from '../core/entity-api.service';
import { ColumnConfig, EntityTableComponent } from '../shared/entity-table.component';
import { environment } from '../../environments/environment';

interface Customer {
  id: number;
  name: string;
}

interface Material {
  id: number;
  code: string;
  name: string;
}

interface WorkCenter {
  id: number;
  code: string;
  name: string;
}

interface BOMItem {
  id?: number;
  item_no?: number; // server-assigned, ignore on write
  item_type: 'raw_material' | 'purchased_component' | 'outside_process';
  description: string;
  qty_per_piece: string; // decimal as string, e.g. "0.350"
  unit: string;
}

interface RoutingStep {
  id?: number;
  step_no?: number; // server-assigned, ignore on write
  work_center: number; // FK id
  operation: string;
  hours_per_piece: string; // decimal as string, e.g. "0.40"
}

interface POLine {
  id?: number;
  line_no?: number;
  drawing_no: string;
  rev: string;
  description: string;
  qty: number;
  material: number | null;
  qty_per_piece: string;
  bom_items: BOMItem[];
  routing_steps: RoutingStep[];
}

interface POReviewNote {
  id: number;
  check_item: string;
  result: string;
  status: 'pending' | 'ok';
  created_at: string;
}

interface PurchaseOrder {
  id?: number;
  po_number: string;
  customer: number;
  po_date: string;
  due_date: string;
  partial_shipments: boolean;
  cert_required: boolean;
  status: 'new' | 'po_received' | 'drawings_loaded' | 'inventory_checked' | 'material_ordered' | 'in_production' | 'delivered';
  notes: string;
  lines: POLine[];
  review_notes: POReviewNote[];
}

const STATUS_OPTIONS: { value: PurchaseOrder['status']; label: string }[] = [
  { value: 'new', label: 'New' },
  { value: 'po_received', label: 'PO Received' },
  { value: 'drawings_loaded', label: 'Drawings Loaded' },
  { value: 'inventory_checked', label: 'Inventory Checked' },
  { value: 'material_ordered', label: 'Material Ordered' },
  { value: 'in_production', label: 'In Production' },
  { value: 'delivered', label: 'Delivered' },
];

const BOM_ITEM_TYPE_OPTIONS: { value: BOMItem['item_type']; label: string }[] = [
  { value: 'raw_material', label: 'Raw Material' },
  { value: 'purchased_component', label: 'Purchased Component' },
  { value: 'outside_process', label: 'Outside Process' },
];

@Component({
  selector: 'app-purchase-orders',
  imports: [EntityTableComponent, ReactiveFormsModule],
  template: `
    <h1>Purchase Orders</h1>
    <div class="table-toolbar">
      <button type="button" class="btn" (click)="onImportClick()">Import PO (PDF)</button>
    </div>
    <app-entity-table
      [columns]="columns"
      [rows]="displayRows()"
      (add)="onAdd()"
      (edit)="onEdit($event)"
      (delete)="onDelete($event)"
    />

    @if (showImportModal()) {
      <div class="modal-backdrop">
        <div class="card form-card">
          <h2>Import PO (PDF)</h2>
          <label>
            PDF File
            <input type="file" accept="application/pdf" (change)="onImportFileSelected($event)" />
          </label>
          @if (importError()) {
            <p class="error">{{ importError() }}</p>
          }
          <div class="form-actions">
            <button type="button" class="btn" (click)="showImportModal.set(false)">Cancel</button>
          </div>
        </div>
      </div>
    }

    @if (showForm()) {
      <div class="modal-backdrop">
        <form class="card form-card po-form" [formGroup]="form" (ngSubmit)="onSubmit()">
          <h2>{{ editingId() ? 'Edit' : 'Add' }} Purchase Order</h2>
          @if (importedNote()) {
            <p class="stat-label">Fields below were guessed from the uploaded PDF — please review before saving.</p>
          }

          <label>
            PO Number
            <input type="text" formControlName="po_number" />
          </label>

          <label>
            Customer
            <select formControlName="customer">
              <option [ngValue]="null">-- select --</option>
              @for (opt of customerOptions(); track opt.value) {
                <option [ngValue]="opt.value">{{ opt.label }}</option>
              }
            </select>
          </label>

          <label>
            PO Date
            <input type="date" formControlName="po_date" />
          </label>

          <label>
            Due Date
            <input type="date" formControlName="due_date" />
          </label>

          <label>
            <input type="checkbox" formControlName="partial_shipments" />
            Partial Shipments
          </label>

          <label>
            <input type="checkbox" formControlName="cert_required" />
            Cert Required
          </label>

          <label>
            Status
            <select formControlName="status">
              @for (opt of statusOptions; track opt.value) {
                <option [ngValue]="opt.value">{{ opt.label }}</option>
              }
            </select>
          </label>

          <label>
            Notes
            <textarea formControlName="notes" rows="2"></textarea>
          </label>

          <div formArrayName="lines">
            <div class="table-toolbar">
              <strong>Lines</strong>
              <button type="button" class="btn btn-small" (click)="addLine()">+ Add line</button>
            </div>
            @for (line of lines.controls; track $index; let i = $index) {
              <div class="line-card" [formGroupName]="i">
                <div class="line-row">
                  <label>Drawing No <input type="text" formControlName="drawing_no" /></label>
                  <label>Rev <input type="text" formControlName="rev" /></label>
                  <label>Description <input type="text" formControlName="description" /></label>
                  <label>Qty <input type="number" formControlName="qty" /></label>
                  <label>
                    Material
                    <select formControlName="material">
                      <option [ngValue]="null">-- select --</option>
                      @for (opt of materialOptions(); track opt.value) {
                        <option [ngValue]="opt.value">{{ opt.label }}</option>
                      }
                    </select>
                  </label>
                  <label>Qty/Piece <input type="number" step="0.001" formControlName="qty_per_piece" /></label>
                  <button type="button" class="btn btn-small btn-danger" (click)="removeLine(i)">Remove line</button>
                </div>

                <div formArrayName="bom_items" class="sub-section">
                  <div class="table-toolbar">
                    <span>BOM Items</span>
                    <button type="button" class="btn btn-small" (click)="addBomItem(i)">+ Add BOM item</button>
                  </div>
                  <table class="table">
                    <thead>
                      <tr>
                        <th>Type</th>
                        <th>Description</th>
                        <th>Qty/Piece</th>
                        <th>Unit</th>
                        <th></th>
                      </tr>
                    </thead>
                    <tbody>
                      @for (item of bomItems(i).controls; track $index; let j = $index) {
                        <tr [formGroupName]="j">
                          <td>
                            <select formControlName="item_type">
                              @for (opt of bomItemTypeOptions; track opt.value) {
                                <option [ngValue]="opt.value">{{ opt.label }}</option>
                              }
                            </select>
                          </td>
                          <td><input type="text" formControlName="description" /></td>
                          <td><input type="number" step="0.001" formControlName="qty_per_piece" /></td>
                          <td><input type="text" formControlName="unit" /></td>
                          <td><button type="button" class="btn btn-small btn-danger" (click)="removeBomItem(i, j)">Remove</button></td>
                        </tr>
                      }
                      @if (!bomItems(i).controls.length) {
                        <tr>
                          <td colspan="5" class="empty">No BOM items.</td>
                        </tr>
                      }
                    </tbody>
                  </table>
                </div>

                <div formArrayName="routing_steps" class="sub-section">
                  <div class="table-toolbar">
                    <span>Routing Steps</span>
                    <button type="button" class="btn btn-small" (click)="addRoutingStep(i)">+ Add routing step</button>
                  </div>
                  <table class="table">
                    <thead>
                      <tr>
                        <th>Work Center</th>
                        <th>Operation</th>
                        <th>Hours/Piece</th>
                        <th></th>
                      </tr>
                    </thead>
                    <tbody>
                      @for (step of routingSteps(i).controls; track $index; let j = $index) {
                        <tr [formGroupName]="j">
                          <td>
                            <select formControlName="work_center">
                              <option [ngValue]="null">-- select --</option>
                              @for (opt of workCenterOptions(); track opt.value) {
                                <option [ngValue]="opt.value">{{ opt.label }}</option>
                              }
                            </select>
                          </td>
                          <td><input type="text" formControlName="operation" /></td>
                          <td><input type="number" step="0.01" formControlName="hours_per_piece" /></td>
                          <td><button type="button" class="btn btn-small btn-danger" (click)="removeRoutingStep(i, j)">Remove</button></td>
                        </tr>
                      }
                      @if (!routingSteps(i).controls.length) {
                        <tr>
                          <td colspan="4" class="empty">No routing steps.</td>
                        </tr>
                      }
                    </tbody>
                  </table>
                </div>
              </div>
            }
            @if (!lines.controls.length) {
              <p class="empty">No lines.</p>
            }
          </div>

          @if (editingId()) {
            <div class="sub-section">
              <strong>Order Review</strong>
              <table class="table">
                <thead>
                  <tr>
                    <th>Check</th>
                    <th>Result</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  @for (note of reviewNotes(); track note.id) {
                    <tr>
                      <td>{{ note.check_item }}</td>
                      <td>{{ note.result }}</td>
                      <td [class.ok]="note.status === 'ok'" [class.bad]="note.status === 'pending'">{{ note.status }}</td>
                    </tr>
                  }
                  @if (!reviewNotes().length) {
                    <tr>
                      <td colspan="3" class="empty">No review notes.</td>
                    </tr>
                  }
                </tbody>
              </table>
              <div class="note-form" [formGroup]="noteForm">
                <input type="text" placeholder="Check" formControlName="check_item" />
                <input type="text" placeholder="Result" formControlName="result" />
                <select formControlName="status">
                  <option value="pending">Pending</option>
                  <option value="ok">OK</option>
                </select>
                <button type="button" class="btn btn-small" (click)="addNote()">Add</button>
              </div>
            </div>
          }

          @if (error()) {
            <p class="error">{{ error() }}</p>
          }

          <div class="form-actions">
            <button type="button" class="btn" (click)="showForm.set(false)">Cancel</button>
            <button type="submit" class="btn btn-primary">Save</button>
          </div>
        </form>
      </div>
    }
  `,
  styles: [
    `
      .po-form {
        width: 760px;
        max-height: 85vh;
        overflow-y: auto;
      }
      .po-form .table-toolbar {
        justify-content: space-between;
        align-items: center;
      }
      .line-card {
        border: 1px solid var(--border, #ddd);
        border-radius: 6px;
        padding: 12px;
        margin-bottom: 12px;
      }
      .line-row {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        align-items: flex-end;
        margin-bottom: 8px;
      }
      .sub-section {
        margin-top: 8px;
      }
      .note-form {
        display: flex;
        gap: 8px;
        margin-top: 8px;
      }
    `,
  ],
})
export class PurchaseOrdersComponent implements OnInit {
  private fb = inject(FormBuilder);
  private http = inject(HttpClient);
  private poApi = inject(EntityApiFactory).forResource<PurchaseOrder>('purchase-orders');
  private customersApi = inject(EntityApiFactory).forResource<Customer>('customers');
  private materialsApi = inject(EntityApiFactory).forResource<Material>('materials');
  private workCentersApi = inject(EntityApiFactory).forResource<WorkCenter>('work-centers');

  statusOptions = STATUS_OPTIONS;
  bomItemTypeOptions = BOM_ITEM_TYPE_OPTIONS;

  columns: ColumnConfig[] = [
    { key: 'po_number', label: 'PO Number' },
    { key: 'customer_name', label: 'Customer' },
    { key: 'po_date', label: 'PO Date' },
    { key: 'due_date', label: 'Due Date' },
    { key: 'status', label: 'Status' },
  ];

  rows = signal<PurchaseOrder[]>([]);
  customers = signal<Customer[]>([]);
  customerOptions = computed(() => this.customers().map((c) => ({ value: c.id, label: c.name })));

  materials = signal<Material[]>([]);
  materialOptions = computed(() => this.materials().map((m) => ({ value: m.id, label: `${m.code} - ${m.name}` })));

  workCenters = signal<WorkCenter[]>([]);
  workCenterOptions = computed(() => this.workCenters().map((w) => ({ value: w.id, label: `${w.code} - ${w.name}` })));

  reviewNotes = signal<POReviewNote[]>([]);

  displayRows = computed(() => {
    const byId = new Map(this.customers().map((c) => [c.id, c.name]));
    return this.rows().map((po) => ({ ...po, customer_name: byId.get(po.customer) ?? po.customer }));
  });

  showForm = signal(false);
  editingId = signal<number | null>(null);
  error = signal('');

  showImportModal = signal(false);
  importError = signal('');
  importedNote = signal(false);

  form: FormGroup = this.fb.group({
    po_number: ['', Validators.required],
    customer: [null as number | null, Validators.required],
    po_date: ['', Validators.required],
    due_date: ['', Validators.required],
    partial_shipments: [false],
    cert_required: [false],
    status: ['new', Validators.required],
    notes: [''],
    lines: this.fb.array([]),
  });

  noteForm: FormGroup = this.fb.group({
    check_item: ['', Validators.required],
    result: ['', Validators.required],
    status: ['pending' as POReviewNote['status'], Validators.required],
  });

  get lines(): FormArray {
    return this.form.get('lines') as FormArray;
  }

  lineGroup(i: number): FormGroup {
    return this.lines.at(i) as FormGroup;
  }

  bomItems(i: number): FormArray {
    return this.lineGroup(i).get('bom_items') as FormArray;
  }

  routingSteps(i: number): FormArray {
    return this.lineGroup(i).get('routing_steps') as FormArray;
  }

  ngOnInit(): void {
    this.customersApi.list().subscribe((customers) => this.customers.set(customers));
    this.materialsApi.list().subscribe((materials) => this.materials.set(materials));
    this.workCentersApi.list().subscribe((workCenters) => this.workCenters.set(workCenters));
    this.load();
  }

  load(): void {
    this.poApi.list().subscribe((rows) => this.rows.set(rows));
  }

  private newBomItem(item?: Partial<BOMItem>): FormGroup {
    return this.fb.group({
      id: [item?.id ?? null],
      item_type: [item?.item_type ?? 'raw_material', Validators.required],
      description: [item?.description ?? ''],
      qty_per_piece: [item?.qty_per_piece ?? '0'],
      unit: [item?.unit ?? ''],
    });
  }

  private newRoutingStep(step?: Partial<RoutingStep>): FormGroup {
    return this.fb.group({
      id: [step?.id ?? null],
      work_center: [step?.work_center ?? null, Validators.required],
      operation: [step?.operation ?? '', Validators.required],
      hours_per_piece: [step?.hours_per_piece ?? '0'],
    });
  }

  private newLine(line?: Partial<POLine>): FormGroup {
    return this.fb.group({
      id: [line?.id ?? null],
      drawing_no: [line?.drawing_no ?? '', Validators.required],
      rev: [line?.rev ?? ''],
      description: [line?.description ?? ''],
      qty: [line?.qty ?? 1, Validators.required],
      material: [line?.material ?? null],
      qty_per_piece: [line?.qty_per_piece ?? '0'],
      bom_items: this.fb.array((line?.bom_items ?? []).map((b) => this.newBomItem(b))),
      routing_steps: this.fb.array((line?.routing_steps ?? []).map((r) => this.newRoutingStep(r))),
    });
  }

  addLine(): void {
    this.lines.push(this.newLine());
  }

  removeLine(i: number): void {
    this.lines.removeAt(i);
  }

  addBomItem(i: number): void {
    this.bomItems(i).push(this.newBomItem());
  }

  removeBomItem(i: number, j: number): void {
    this.bomItems(i).removeAt(j);
  }

  addRoutingStep(i: number): void {
    this.routingSteps(i).push(this.newRoutingStep());
  }

  removeRoutingStep(i: number, j: number): void {
    this.routingSteps(i).removeAt(j);
  }

  onAdd(): void {
    this.editingId.set(null);
    this.error.set('');
    this.importedNote.set(false);
    this.reviewNotes.set([]);
    this.form.reset({
      po_number: '',
      customer: null,
      po_date: '',
      due_date: '',
      partial_shipments: false,
      cert_required: false,
      status: 'new',
      notes: '',
    });
    this.lines.clear();
    this.showForm.set(true);
  }

  onEdit(row: PurchaseOrder): void {
    this.editingId.set(row.id ?? null);
    this.error.set('');
    this.importedNote.set(false);
    this.reviewNotes.set(row.review_notes ?? []);
    this.form.reset({
      po_number: row.po_number,
      customer: row.customer,
      po_date: row.po_date,
      due_date: row.due_date,
      partial_shipments: row.partial_shipments,
      cert_required: row.cert_required,
      status: row.status,
      notes: row.notes,
    });
    this.lines.clear();
    for (const line of row.lines ?? []) {
      this.lines.push(this.newLine(line));
    }
    this.showForm.set(true);
  }

  onDelete(row: PurchaseOrder): void {
    if (!confirm('Delete this record?')) return;
    this.poApi.delete(row.id!).subscribe(() => this.load());
  }

  onImportClick(): void {
    this.importError.set('');
    this.showImportModal.set(true);
  }

  onImportFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    input.value = '';
    if (!file) return;
    this.importError.set('');
    const formData = new FormData();
    formData.append('file', file);
    this.http
      .post<{ raw_text: string; guessed: { po_number: string | null; due_date: string | null } }>(
        `${environment.apiUrl}/po-import/parse/`,
        formData
      )
      .subscribe({
        next: (res) => {
          this.showImportModal.set(false);
          this.onAdd();
          this.importedNote.set(true);
          if (res.guessed.po_number) this.form.patchValue({ po_number: res.guessed.po_number });
          if (res.guessed.due_date) this.form.patchValue({ due_date: res.guessed.due_date });
        },
        error: (err) => this.importError.set(extractErrorMessage(err)),
      });
  }

  addNote(): void {
    const id = this.editingId();
    if (!id || this.noteForm.invalid) return;
    this.http
      .post<POReviewNote>(`${environment.apiUrl}/purchase-orders/${id}/review-notes/`, this.noteForm.value)
      .subscribe((note) => {
        this.reviewNotes.update((notes) => [...notes, note]);
        this.noteForm.reset({ check_item: '', result: '', status: 'pending' });
      });
  }

  onSubmit(): void {
    if (!this.lines.length) {
      this.error.set('At least one line is required.');
      return;
    }
    if (this.form.invalid) {
      this.error.set('Please fill in all required fields.');
      return;
    }
    this.error.set('');
    // review_notes is read-only and never part of this form, so form.value naturally excludes it.
    const payload = this.form.value as PurchaseOrder;
    const id = this.editingId();
    const req = id ? this.poApi.update(id, payload) : this.poApi.create(payload);
    req.subscribe(() => {
      this.showForm.set(false);
      this.load();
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
