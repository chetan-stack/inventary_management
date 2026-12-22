import { Component, EventEmitter, Input, Output } from '@angular/core';

export interface ColumnConfig {
  key: string;
  label: string;
  /** Optional custom display for FK columns etc.; falls back to formatValue(row[key]) when omitted. */
  format?: (row: any) => string;
  /** Optional CSS class(es) for the cell, e.g. to color a status/result column. */
  cssClass?: (row: any) => string;
}

@Component({
  selector: 'app-entity-table',
  template: `
    <div class="table-toolbar">
      <button class="btn btn-primary" (click)="add.emit()">+ Add</button>
    </div>
    <table class="table">
      <thead>
        <tr>
          @for (col of columns; track col.key) {
            <th>{{ col.label }}</th>
          }
          <th></th>
        </tr>
      </thead>
      <tbody>
        @for (row of rows; track row.id) {
          <tr>
            @for (col of columns; track col.key) {
              <td [class]="col.cssClass ? col.cssClass(row) : ''">{{ col.format ? col.format(row) : formatValue(row[col.key]) }}</td>
            }
            <td class="actions">
              <button class="btn btn-small" (click)="edit.emit(row)">Edit</button>
              <button class="btn btn-small btn-danger" (click)="delete.emit(row)">Delete</button>
            </td>
          </tr>
        }
        @if (!rows.length) {
          <tr>
            <td [attr.colspan]="columns.length + 1" class="empty">No records.</td>
          </tr>
        }
      </tbody>
    </table>
  `,
})
export class EntityTableComponent {
  @Input() columns: ColumnConfig[] = [];
  @Input() rows: any[] = [];

  @Output() add = new EventEmitter<void>();
  @Output() edit = new EventEmitter<any>();
  @Output() delete = new EventEmitter<any>();

  formatValue(value: unknown): string {
    if (typeof value === 'boolean') return value ? 'Yes' : 'No';
    return value == null ? '' : String(value);
  }
}
