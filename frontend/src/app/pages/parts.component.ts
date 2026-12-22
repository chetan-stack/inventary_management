import { Component, OnInit, inject, signal } from '@angular/core';
import { EntityApiFactory } from '../core/entity-api.service';
import { MasterDataPageComponent } from '../shared/master-data-page.component';
import { ColumnConfig } from '../shared/entity-table.component';
import { FieldConfig } from '../shared/entity-form.component';

interface Material {
  id: number;
  code: string;
  name: string;
}

@Component({
  selector: 'app-parts',
  imports: [MasterDataPageComponent],
  template: `
    <app-master-data-page title="Parts" resourcePath="parts" [columns]="columns" [fields]="fields()" />
  `,
})
export class PartsComponent implements OnInit {
  private materialsApi = inject(EntityApiFactory).forResource<Material>('materials');

  columns: ColumnConfig[] = [
    { key: 'drawing_no', label: 'Drawing No' },
    { key: 'rev', label: 'Rev' },
    { key: 'description', label: 'Description' },
    { key: 'unit', label: 'Unit' },
    { key: 'is_active', label: 'Active' },
  ];

  fields = signal<FieldConfig[]>([
    { key: 'drawing_no', label: 'Drawing No', type: 'text' },
    { key: 'rev', label: 'Rev', type: 'text' },
    { key: 'description', label: 'Description', type: 'text' },
    { key: 'material', label: 'Material', type: 'select', options: [] },
    { key: 'unit', label: 'Unit', type: 'text' },
    { key: 'is_active', label: 'Active', type: 'checkbox' },
  ]);

  ngOnInit(): void {
    this.materialsApi.list().subscribe((materials) => {
      const options = materials.map((m) => ({ value: m.id, label: `${m.code} - ${m.name}` }));
      this.fields.update((fields) =>
        fields.map((f) => (f.key === 'material' ? { ...f, options } : f)),
      );
    });
  }
}
