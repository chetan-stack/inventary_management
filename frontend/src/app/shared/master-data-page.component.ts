import { Component, Input, OnInit, inject, signal } from '@angular/core';
import { EntityApiFactory } from '../core/entity-api.service';
import { ColumnConfig, EntityTableComponent } from './entity-table.component';
import { EntityFormComponent, FieldConfig } from './entity-form.component';

/**
 * Glue component shared by every master-data page (customers, suppliers, materials,
 * parts, work centers): wires a resource path + columns/fields config into the
 * generic table + form, so each page component only needs to supply config.
 */
@Component({
  selector: 'app-master-data-page',
  imports: [EntityTableComponent, EntityFormComponent],
  template: `
    <h1>{{ title }}</h1>
    <app-entity-table
      [columns]="columns"
      [rows]="rows()"
      (add)="onAdd()"
      (edit)="onEdit($event)"
      (delete)="onDelete($event)"
    />
    @if (showForm()) {
      <app-entity-form [fields]="fields" [model]="selected()" (save)="onSave($event)" (cancel)="showForm.set(false)" />
    }
  `,
})
export class MasterDataPageComponent<T extends { id?: number }> implements OnInit {
  @Input() title = '';
  @Input() resourcePath = '';
  @Input() columns: ColumnConfig[] = [];
  @Input() fields: FieldConfig[] = [];

  private apiFactory = inject(EntityApiFactory);
  private api = this.apiFactory.forResource<T>('');

  rows = signal<T[]>([]);
  selected = signal<any>({});
  showForm = signal(false);

  ngOnInit(): void {
    this.api = this.apiFactory.forResource<T>(this.resourcePath);
    this.load();
  }

  load(): void {
    this.api.list().subscribe((rows) => this.rows.set(rows));
  }

  onAdd(): void {
    this.selected.set({});
    this.showForm.set(true);
  }

  onEdit(row: any): void {
    this.selected.set(row);
    this.showForm.set(true);
  }

  onDelete(row: any): void {
    if (!confirm(`Delete this record?`)) return;
    this.api.delete(row.id).subscribe(() => this.load());
  }

  onSave(value: any): void {
    const req = value.id ? this.api.update(value.id, value) : this.api.create(value);
    req.subscribe(() => {
      this.showForm.set(false);
      this.load();
    });
  }
}
