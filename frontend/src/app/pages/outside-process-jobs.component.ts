import { Component, OnInit, inject, signal } from '@angular/core';
import { EntityApiFactory } from '../core/entity-api.service';
import { MasterDataPageComponent } from '../shared/master-data-page.component';
import { ColumnConfig } from '../shared/entity-table.component';
import { FieldConfig } from '../shared/entity-form.component';

interface Supplier {
  id: number;
  name: string;
}

interface WorkOrderLite {
  id: number;
}

const STATUS_OPTIONS = [
  { value: 'pending', label: 'Pending' },
  { value: 'returned', label: 'Returned' },
];

@Component({
  selector: 'app-outside-process-jobs',
  imports: [MasterDataPageComponent],
  template: `
    <app-master-data-page
      title="Outside Processing"
      resourcePath="outside-process-jobs"
      [columns]="columns()"
      [fields]="fields()"
    />
  `,
})
export class OutsideProcessJobsComponent implements OnInit {
  private suppliersApi = inject(EntityApiFactory).forResource<Supplier>('suppliers');
  private workOrdersApi = inject(EntityApiFactory).forResource<WorkOrderLite>('work-orders');

  private suppliers = signal<Supplier[]>([]);

  columns = signal<ColumnConfig[]>([
    { key: 'vendor', label: 'Vendor', format: (row) => this.suppliers().find((s) => s.id === row.vendor)?.name ?? String(row.vendor) },
    { key: 'process', label: 'Process' },
    { key: 'sent_date', label: 'Sent Date' },
    { key: 'return_date', label: 'Return Date' },
    { key: 'status', label: 'Status' },
  ]);

  fields = signal<FieldConfig[]>([
    { key: 'work_order', label: 'Work Order', type: 'select', options: [] },
    { key: 'vendor', label: 'Vendor', type: 'select', options: [] },
    { key: 'process', label: 'Process', type: 'text' },
    { key: 'sent_date', label: 'Sent Date', type: 'date' },
    { key: 'return_date', label: 'Return Date', type: 'date' },
    { key: 'status', label: 'Status', type: 'select', options: STATUS_OPTIONS },
  ]);

  ngOnInit(): void {
    this.suppliersApi.list().subscribe((suppliers) => {
      this.suppliers.set(suppliers);
      const options = suppliers.map((s) => ({ value: s.id, label: s.name }));
      this.fields.update((fields) => fields.map((f) => (f.key === 'vendor' ? { ...f, options } : f)));
    });
    this.workOrdersApi.list().subscribe((workOrders) => {
      const options = workOrders.map((w) => ({ value: w.id, label: `Work Order #${w.id}` }));
      this.fields.update((fields) => fields.map((f) => (f.key === 'work_order' ? { ...f, options } : f)));
    });
  }
}
