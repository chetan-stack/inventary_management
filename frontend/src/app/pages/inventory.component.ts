import { Component } from '@angular/core';
import { MasterDataPageComponent } from '../shared/master-data-page.component';
import { ColumnConfig } from '../shared/entity-table.component';
import { FieldConfig } from '../shared/entity-form.component';

interface Inventory {
  id?: number;
  item_type: 'raw_material' | 'purchased_component' | 'outside_process';
  description: string;
  unit: string;
  on_hand: string;
}

const ITEM_TYPE_OPTIONS = [
  { value: 'raw_material', label: 'Raw Material' },
  { value: 'purchased_component', label: 'Purchased Component' },
  { value: 'outside_process', label: 'Outside Process' },
];

@Component({
  selector: 'app-inventory',
  imports: [MasterDataPageComponent],
  template: `
    <app-master-data-page title="Inventory" resourcePath="inventory" [columns]="columns" [fields]="fields" />
  `,
})
export class InventoryComponent {
  columns: ColumnConfig[] = [
    { key: 'item_type', label: 'Item Type' },
    { key: 'description', label: 'Description' },
    { key: 'unit', label: 'Unit' },
    { key: 'on_hand', label: 'On Hand' },
  ];

  fields: FieldConfig[] = [
    { key: 'item_type', label: 'Item Type', type: 'select', options: ITEM_TYPE_OPTIONS },
    { key: 'description', label: 'Description', type: 'text' },
    { key: 'unit', label: 'Unit', type: 'text' },
    { key: 'on_hand', label: 'On Hand', type: 'number' },
  ];
}
