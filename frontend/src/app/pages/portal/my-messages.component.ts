import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormBuilder, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { environment } from '../../../environments/environment';

interface PortalOrderLite {
  id: number;
  po_number: string;
}

interface PortalMessage {
  id?: number;
  purchase_order: number | null;
  subject: string;
  body: string;
  from_customer: boolean;
  created_at?: string;
}

@Component({
  selector: 'app-my-messages',
  imports: [ReactiveFormsModule],
  template: `
    <h1>Messages</h1>
    <form class="card form-card" [formGroup]="form" (ngSubmit)="onSend()">
      <label>
        Order (optional)
        <select formControlName="purchase_order">
          <option [ngValue]="null">-</option>
          @for (o of orders(); track o.id) {
            <option [ngValue]="o.id">{{ o.po_number }}</option>
          }
        </select>
      </label>
      <label>
        Subject
        <input type="text" formControlName="subject" />
      </label>
      <label>
        Message
        <textarea formControlName="body" rows="3"></textarea>
      </label>
      @if (sendError()) {
        <p class="error">{{ sendError() }}</p>
      }
      <div class="form-actions">
        <button type="submit" class="btn btn-primary">Send</button>
      </div>
    </form>

    @for (msg of messages(); track msg.id) {
      <div class="card">
        <strong>{{ msg.subject }}</strong>
        <p>{{ msg.body }}</p>
        <p class="meta">{{ msg.from_customer ? 'You' : 'Shop' }} &middot; {{ msg.created_at }}</p>
      </div>
    }
    @if (!messages().length) {
      <p class="empty">No messages.</p>
    }
  `,
})
export class MyMessagesComponent implements OnInit {
  private fb = inject(FormBuilder);
  private http = inject(HttpClient);

  orders = signal<PortalOrderLite[]>([]);
  allMessages = signal<PortalMessage[]>([]);
  messages = computed(() =>
    [...this.allMessages()].sort((a, b) => (b.created_at ?? '').localeCompare(a.created_at ?? '')),
  );
  sendError = signal('');

  form: FormGroup = this.fb.group({
    purchase_order: [null],
    subject: [''],
    body: [''],
  });

  ngOnInit(): void {
    this.http
      .get<PortalOrderLite[]>(`${environment.apiUrl}/portal/orders/`)
      .subscribe((orders) => this.orders.set(orders));
    this.load();
  }

  load(): void {
    this.http.get<PortalMessage[]>(`${environment.apiUrl}/portal/messages/`).subscribe((rows) => this.allMessages.set(rows));
  }

  onSend(): void {
    this.sendError.set('');
    this.http.post(`${environment.apiUrl}/portal/messages/`, this.form.value).subscribe({
      next: () => {
        this.form.reset({ purchase_order: null, subject: '', body: '' });
        this.load();
      },
      error: (err) => this.sendError.set(extractErrorMessage(err)),
    });
  }
}

function extractErrorMessage(err: any): string {
  const body = err?.error;
  if (!body) return 'Something went wrong.';
  if (typeof body === 'string') return body;
  if (body.detail) return body.detail;
  const firstKey = Object.keys(body)[0];
  const val = firstKey ? body[firstKey] : null;
  return Array.isArray(val) ? val[0] : String(val ?? 'Something went wrong.');
}
