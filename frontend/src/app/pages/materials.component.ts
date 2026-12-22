import { Component } from '@angular/core';
import { MasterDataPageComponent } from '../shared/master-data-page.component';
import { ColumnConfig } from '../shared/entity-table.component';
import { FieldConfig } from '../shared/entity-form.component';

interface Material {
  id: number;
  code: string;
  name: string;
  unit: string;
  is_active: boolean;
}

@Component({
  selector: 'app-materials',
  imports: [MasterDataPageComponent],
  template: `
    <app-master-data-page title="Materials" resourcePath="materials" [columns]="columns" [fields]="fields" />
  `,
})
export class MaterialsComponent {
  columns: ColumnConfig[] = [
    { key: 'code', label: 'Code' },
    { key: 'name', label: 'Name' },
    { key: 'unit', label: 'Unit' },
    { key: 'is_active', label: 'Active' },
  ];

  fields: FieldConfig[] = [
    { key: 'code', label: 'Code', type: 'text' },
    { key: 'name', label: 'Name', type: 'text' },
    { key: 'unit', label: 'Unit', type: 'text' },
    { key: 'is_active', label: 'Active', type: 'checkbox' },
  ];
}
