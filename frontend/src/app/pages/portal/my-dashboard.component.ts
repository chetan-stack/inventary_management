import { Component, OnInit, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { forkJoin } from 'rxjs';
import { AuthService } from '../../auth/auth.service';
import { environment } from '../../../environments/environment';

interface Counts {
  openOrders: number;
  pendingQuotes: number;
  unpaidInvoices: number;
}

@Component({
  selector: 'app-my-dashboard',
  template: `
    <h1>Welcome{{ auth.currentUser()?.username ? ', ' + auth.currentUser()?.username : '' }}</h1>
    <div class="cards">
      <div class="card stat-card">
        <div class="stat-value">{{ counts().openOrders }}</div>
        <div class="stat-label">Open Orders</div>
      </div>
      <div class="card stat-card">
        <div class="stat-value">{{ counts().pendingQuotes }}</div>
        <div class="stat-label">Pending Quotes</div>
      </div>
      <div class="card stat-card">
        <div class="stat-value">{{ counts().unpaidInvoices }}</div>
        <div class="stat-label">Unpaid Invoices</div>
      </div>
    </div>
  `,
})
export class MyDashboardComponent implements OnInit {
  auth = inject(AuthService);
  private http = inject(HttpClient);

  counts = signal<Counts>({ openOrders: 0, pendingQuotes: 0, unpaidInvoices: 0 });

  ngOnInit(): void {
    forkJoin({
      orders: this.http.get<any[]>(`${environment.apiUrl}/portal/orders/`),
      quotes: this.http.get<any[]>(`${environment.apiUrl}/portal/quotes/`),
      invoices: this.http.get<any[]>(`${environment.apiUrl}/portal/invoices/`),
    }).subscribe(({ orders, quotes, invoices }) =>
      this.counts.set({
        openOrders: orders.filter((o) => o.status !== 'delivered').length,
        pendingQuotes: quotes.filter((q) => q.status === 'pending').length,
        unpaidInvoices: invoices.filter((i) => i.status !== 'paid').length,
      }),
    );
  }
}
