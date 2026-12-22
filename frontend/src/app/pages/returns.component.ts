import { Component, OnInit, inject, signal } from '@angular/core';
import { EntityApiFactory } from '../core/entity-api.service';
import { MasterDataPageComponent } from '../shared/master-data-page.component';
import { ColumnConfig } from '../shared/entity-table.component';
import { FieldConfig } from '../shared/entity-form.component';

interface PurchaseOrderLite {
  id: number;
  po_number: string;
}

const STATUS_OPTIONS = [
  { value: 'pending', label: 'Pending' },
  { value: 'resolved', label: 'Resolved' },
];

@Component({
  selector: 'app-returns',
  imports: [MasterDataPageComponent],
  template: `
    <app-master-data-page title="Returns" resourcePath="returns" [columns]="columns()" [fields]="fields()" />
  `,
})
export class ReturnsComponent implements OnInit {
  private purchaseOrdersApi = inject(EntityApiFactory).forResource<PurchaseOrderLite>('purchase-orders');

  private purchaseOrders = signal<PurchaseOrderLite[]>([]);

  columns = signal<ColumnConfig[]>([
    {
      key: 'purchase_order',
      label: 'Purchase Order',
      format: (row) =>
        this.purchaseOrders().find((p) => p.id === row.purchase_order)?.po_number ?? String(row.purchase_order),
    },
    { key: 'qty', label: 'Qty' },
    { key: 'problem', label: 'Problem' },
    { key: 'status', label: 'Status' },
  ]);

  fields = signal<FieldConfig[]>([
    { key: 'purchase_order', label: 'Purchase Order', type: 'select', options: [] },
    { key: 'qty', label: 'Qty', type: 'number' },
    { key: 'problem', label: 'Problem', type: 'text' },
    { key: 'status', label: 'Status', type: 'select', options: STATUS_OPTIONS },
  ]);

  ngOnInit(): void {
    this.purchaseOrdersApi.list().subscribe((pos) => {
      this.purchaseOrders.set(pos);
      const options = pos.map((p) => ({ value: p.id, label: p.po_number }));
      this.fields.update((fields) => fields.map((f) => (f.key === 'purchase_order' ? { ...f, options } : f)));
    });
  }
}
