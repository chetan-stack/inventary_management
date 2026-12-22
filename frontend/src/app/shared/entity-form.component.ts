import { Component, EventEmitter, Input, OnChanges, Output, SimpleChanges, inject } from '@angular/core';
import { FormBuilder, FormGroup, ReactiveFormsModule } from '@angular/forms';

export interface FieldOption {
  value: unknown;
  label: string;
}

export interface FieldConfig {
  key: string;
  label: string;
  type: 'text' | 'number' | 'checkbox' | 'select' | 'date';
  options?: FieldOption[];
}

@Component({
  selector: 'app-entity-form',
  imports: [ReactiveFormsModule],
  template: `
    <div class="modal-backdrop">
      <form class="card form-card" [formGroup]="form" (ngSubmit)="onSubmit()">
        <h2>{{ model?.id ? 'Edit' : 'Add' }}</h2>
        @for (field of fields; track field.key) {
          <label>
            {{ field.label }}
            @switch (field.type) {
              @case ('checkbox') {
                <input type="checkbox" [formControlName]="field.key" />
              }
              @case ('select') {
                <select [formControlName]="field.key">
                  <option [ngValue]="null">-- select --</option>
                  @for (opt of field.options; track opt.value) {
                    <option [ngValue]="opt.value">{{ opt.label }}</option>
                  }
                </select>
              }
              @case ('number') {
                <input type="number" [formControlName]="field.key" />
              }
              @case ('date') {
                <input type="date" [formControlName]="field.key" />
              }
              @default {
                <input type="text" [formControlName]="field.key" />
              }
            }
          </label>
        }
        <div class="form-actions">
          <button type="button" class="btn" (click)="cancel.emit()">Cancel</button>
          <button type="submit" class="btn btn-primary">Save</button>
        </div>
      </form>
    </div>
  `,
})
export class EntityFormComponent implements OnChanges {
  @Input() fields: FieldConfig[] = [];
  @Input() model: any = {};

  @Output() save = new EventEmitter<any>();
  @Output() cancel = new EventEmitter<void>();

  private fb = inject(FormBuilder);
  form: FormGroup = this.fb.group({});

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['fields'] || changes['model']) {
      this.buildForm();
    }
  }

  private buildForm(): void {
    const group: Record<string, unknown> = {};
    for (const field of this.fields) {
      const fallback = field.type === 'checkbox' ? false : field.type === 'select' ? null : ''; // 'date' falls back to '' same as 'text'
      group[field.key] = [this.model?.[field.key] ?? fallback];
    }
    this.form = this.fb.group(group);
  }

  onSubmit(): void {
    this.save.emit({ ...this.model, ...this.form.value });
  }
}
