import { Component } from '@angular/core';
import { MasterDataPageComponent } from '../shared/master-data-page.component';
import { ColumnConfig } from '../shared/entity-table.component';
import { FieldConfig } from '../shared/entity-form.component';

interface WorkCenter {
  id: number;
  code: string;
  name: string;
  is_active: boolean;
}

@Component({
  selector: 'app-work-centers',
  imports: [MasterDataPageComponent],
  template: `
    <app-master-data-page title="Work Centers" resourcePath="work-centers" [columns]="columns" [fields]="fields" />
  `,
})
export class WorkCentersComponent {
  columns: ColumnConfig[] = [
    { key: 'code', label: 'Code' },
    { key: 'name', label: 'Name' },
    { key: 'is_active', label: 'Active' },
  ];

  fields: FieldConfig[] = [
    { key: 'code', label: 'Code', type: 'text' },
    { key: 'name', label: 'Name', type: 'text' },
    { key: 'is_active', label: 'Active', type: 'checkbox' },
  ];
}
