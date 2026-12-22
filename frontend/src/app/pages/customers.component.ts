import { Component } from '@angular/core';
import { MasterDataPageComponent } from '../shared/master-data-page.component';
import { ColumnConfig } from '../shared/entity-table.component';
import { FieldConfig } from '../shared/entity-form.component';

interface Customer {
  id: number;
  name: string;
  contact_name: string;
  email: string;
  phone: string;
  address: string;
  is_active: boolean;
}

@Component({
  selector: 'app-customers',
  imports: [MasterDataPageComponent],
  template: `
    <app-master-data-page title="Customers" resourcePath="customers" [columns]="columns" [fields]="fields" />
  `,
})
export class CustomersComponent {
  columns: ColumnConfig[] = [
    { key: 'name', label: 'Name' },
    { key: 'contact_name', label: 'Contact' },
    { key: 'email', label: 'Email' },
    { key: 'phone', label: 'Phone' },
    { key: 'is_active', label: 'Active' },
  ];

  fields: FieldConfig[] = [
    { key: 'name', label: 'Name', type: 'text' },
    { key: 'contact_name', label: 'Contact Name', type: 'text' },
    { key: 'email', label: 'Email', type: 'text' },
    { key: 'phone', label: 'Phone', type: 'text' },
    { key: 'address', label: 'Address', type: 'text' },
    { key: 'is_active', label: 'Active', type: 'checkbox' },
  ];
}
