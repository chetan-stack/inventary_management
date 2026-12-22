import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormBuilder, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { environment } from '../../environments/environment';

interface CompanySettings {
  id: number;
  name: string;
  address: string;
  tax_rate: string;
  currency: string;
  timezone: string;
  po_number_prefix: string;
}

@Component({
  selector: 'app-company-settings',
  imports: [ReactiveFormsModule],
  template: `
    <h1>Company Settings</h1>
    <form class="card form-card" [formGroup]="form" (ngSubmit)="onSubmit()">
      <label>Name<p>{{ name() }}</p></label>
      <label>Address<textarea formControlName="address" rows="3"></textarea></label>
      <label>Tax Rate<input type="number" step="0.01" formControlName="tax_rate" /></label>
      <label>Currency<input type="text" formControlName="currency" /></label>
      <label>Timezone<input type="text" formControlName="timezone" /></label>
      <label>PO Number Prefix<input type="text" formControlName="po_number_prefix" /></label>
      <div class="form-actions">
        @if (saved()) {
          <span class="ok">Saved</span>
        }
        <button type="submit" class="btn btn-primary">Save</button>
      </div>
    </form>
  `,
})
export class CompanySettingsComponent implements OnInit {
  private http = inject(HttpClient);
  private fb = inject(FormBuilder);

  name = signal('');
  saved = signal(false);

  form: FormGroup = this.fb.group({
    address: [''],
    tax_rate: ['0'],
    currency: [''],
    timezone: [''],
    po_number_prefix: [''],
  });

  ngOnInit(): void {
    this.http.get<CompanySettings>(`${environment.apiUrl}/company-settings/`).subscribe((s) => {
      this.name.set(s.name);
      this.form.reset({
        address: s.address,
        tax_rate: s.tax_rate,
        currency: s.currency,
        timezone: s.timezone,
        po_number_prefix: s.po_number_prefix,
      });
    });
    this.form.valueChanges.subscribe(() => this.saved.set(false));
  }

  onSubmit(): void {
    this.http.patch<CompanySettings>(`${environment.apiUrl}/company-settings/`, this.form.value).subscribe(() => {
      this.saved.set(true);
    });
  }
}
