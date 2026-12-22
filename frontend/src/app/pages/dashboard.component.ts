import { Component, OnInit, inject, signal } from '@angular/core';
import { forkJoin } from 'rxjs';
import { EntityApiFactory } from '../core/entity-api.service';

interface Counts {
  customers: number;
  suppliers: number;
  materials: number;
  parts: number;
  workCenters: number;
}

@Component({
  selector: 'app-dashboard',
  template: `
    <h1>Dashboard</h1>
    <div class="cards">
      <div class="card stat-card">
        <div class="stat-value">{{ counts().customers }}</div>
        <div class="stat-label">Customers</div>
      </div>
      <div class="card stat-card">
        <div class="stat-value">{{ counts().suppliers }}</div>
        <div class="stat-label">Suppliers</div>
      </div>
      <div class="card stat-card">
        <div class="stat-value">{{ counts().materials }}</div>
        <div class="stat-label">Materials</div>
      </div>
      <div class="card stat-card">
        <div class="stat-value">{{ counts().parts }}</div>
        <div class="stat-label">Parts</div>
      </div>
      <div class="card stat-card">
        <div class="stat-value">{{ counts().workCenters }}</div>
        <div class="stat-label">Work Centers</div>
      </div>
    </div>
  `,
})
export class DashboardComponent implements OnInit {
  private api = inject(EntityApiFactory);

  counts = signal<Counts>({ customers: 0, suppliers: 0, materials: 0, parts: 0, workCenters: 0 });

  ngOnInit(): void {
    forkJoin({
      customers: this.api.forResource('customers').list(),
      suppliers: this.api.forResource('suppliers').list(),
      materials: this.api.forResource('materials').list(),
      parts: this.api.forResource('parts').list(),
      workCenters: this.api.forResource('work-centers').list(),
    }).subscribe((results) =>
      this.counts.set({
        customers: results.customers.length,
        suppliers: results.suppliers.length,
        materials: results.materials.length,
        parts: results.parts.length,
        workCenters: results.workCenters.length,
      }),
    );
  }
}
