import { Component, OnInit, inject } from '@angular/core';
import { EntityApiFactory } from '../core/entity-api.service';
import { MasterDataPageComponent } from '../shared/master-data-page.component';
import { ColumnConfig } from '../shared/entity-table.component';
import { FieldConfig } from '../shared/entity-form.component';

interface WorkOrderLite {
  id: number;
}

const TYPE_OPTIONS = [
  { value: 'first_article', label: 'First Article' },
  { value: 'in_process', label: 'In-Process' },
  { value: 'final', label: 'Final' },
];

const RESULT_OPTIONS = [
  { value: 'pending', label: 'Pending' },
  { value: 'passed', label: 'Passed' },
  { value: 'rework', label: 'Rework' },
  { value: 'scrap', label: 'Scrap' },
];

@Component({
  selector: 'app-inspections',
  imports: [MasterDataPageComponent],
  template: `
    <app-master-data-page
      title="Inspections"
      resourcePath="inspections"
      [columns]="columns"
      [fields]="fields"
    />
  `,
})
export class InspectionsComponent implements OnInit {
  private workOrdersApi = inject(EntityApiFactory).forResource<WorkOrderLite>('work-orders');

  columns: ColumnConfig[] = [
    { key: 'work_order', label: 'Work Order', format: (row) => `Work Order #${row.work_order}` },
    { key: 'inspection_type', label: 'Type', format: (row) => TYPE_OPTIONS.find((o) => o.value === row.inspection_type)?.label ?? row.inspection_type },
    { key: 'qty', label: 'Qty' },
    {
      key: 'result',
      label: 'Result',
      format: (row) => RESULT_OPTIONS.find((o) => o.value === row.result)?.label ?? row.result,
      cssClass: (row) => (row.result === 'passed' ? 'ok' : row.result === 'rework' || row.result === 'scrap' ? 'bad' : ''),
    },
  ];

  fields: FieldConfig[] = [
    { key: 'work_order', label: 'Work Order', type: 'select', options: [] },
    { key: 'inspection_type', label: 'Inspection Type', type: 'select', options: TYPE_OPTIONS },
    { key: 'qty', label: 'Qty', type: 'number' },
    { key: 'measured_value', label: 'Measured Value', type: 'text' },
    { key: 'result', label: 'Result', type: 'select', options: RESULT_OPTIONS },
  ];

  ngOnInit(): void {
    this.workOrdersApi.list().subscribe((workOrders) => {
      const options = workOrders.map((w) => ({ value: w.id, label: `Work Order #${w.id}` }));
      this.fields = this.fields.map((f) => (f.key === 'work_order' ? { ...f, options } : f));
    });
  }
}
