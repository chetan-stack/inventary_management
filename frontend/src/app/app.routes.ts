import { Routes } from '@angular/router';
import { authGuard } from './auth/auth.guard';
import { LoginComponent } from './auth/login.component';
import { DashboardComponent } from './pages/dashboard.component';
import { PurchaseOrdersComponent } from './pages/purchase-orders.component';
import { QuotesComponent } from './pages/quotes.component';
import { InventoryComponent } from './pages/inventory.component';
import { InventoryCheckComponent } from './pages/inventory-check.component';
import { SupplierOrdersComponent } from './pages/supplier-orders.component';
import { CustomersComponent } from './pages/customers.component';
import { SuppliersComponent } from './pages/suppliers.component';
import { MaterialsComponent } from './pages/materials.component';
import { PartsComponent } from './pages/parts.component';
import { WorkCentersComponent } from './pages/work-centers.component';
import { ShopFloorComponent } from './pages/shop-floor.component';
import { WorkOrdersComponent } from './pages/work-orders.component';
import { ScheduleSuggestionsComponent } from './pages/schedule-suggestions.component';
import { OutsideProcessJobsComponent } from './pages/outside-process-jobs.component';
import { InspectionsComponent } from './pages/inspections.component';
import { ShipmentsComponent } from './pages/shipments.component';
import { DeliveryProgressComponent } from './pages/delivery-progress.component';
import { InvoicesComponent } from './pages/invoices.component';
import { ReturnsComponent } from './pages/returns.component';
import { NotificationsComponent } from './pages/notifications.component';
import { CompanySettingsComponent } from './pages/company-settings.component';
import { MyDashboardComponent } from './pages/portal/my-dashboard.component';
import { MyOrdersComponent } from './pages/portal/my-orders.component';
import { MyQuotesComponent } from './pages/portal/my-quotes.component';
import { MyShipmentsComponent } from './pages/portal/my-shipments.component';
import { MyInvoicesComponent } from './pages/portal/my-invoices.component';
import { MyMessagesComponent } from './pages/portal/my-messages.component';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'dashboard' },
  { path: 'login', component: LoginComponent },
  { path: 'dashboard', component: DashboardComponent, canActivate: [authGuard] },
  { path: 'quotes', component: QuotesComponent, canActivate: [authGuard] },
  { path: 'purchase-orders', component: PurchaseOrdersComponent, canActivate: [authGuard] },
  { path: 'inventory', component: InventoryComponent, canActivate: [authGuard] },
  { path: 'inventory-check', component: InventoryCheckComponent, canActivate: [authGuard] },
  { path: 'supplier-orders', component: SupplierOrdersComponent, canActivate: [authGuard] },
  { path: 'shop-floor', component: ShopFloorComponent, canActivate: [authGuard] },
  { path: 'work-orders', component: WorkOrdersComponent, canActivate: [authGuard] },
  { path: 'schedule-suggestions', component: ScheduleSuggestionsComponent, canActivate: [authGuard] },
  { path: 'outside-process-jobs', component: OutsideProcessJobsComponent, canActivate: [authGuard] },
  { path: 'inspections', component: InspectionsComponent, canActivate: [authGuard] },
  { path: 'shipments', component: ShipmentsComponent, canActivate: [authGuard] },
  { path: 'delivery-progress', component: DeliveryProgressComponent, canActivate: [authGuard] },
  { path: 'invoices', component: InvoicesComponent, canActivate: [authGuard] },
  { path: 'customers', component: CustomersComponent, canActivate: [authGuard] },
  { path: 'suppliers', component: SuppliersComponent, canActivate: [authGuard] },
  { path: 'materials', component: MaterialsComponent, canActivate: [authGuard] },
  { path: 'parts', component: PartsComponent, canActivate: [authGuard] },
  { path: 'work-centers', component: WorkCentersComponent, canActivate: [authGuard] },
  { path: 'returns', component: ReturnsComponent, canActivate: [authGuard] },
  { path: 'notifications', component: NotificationsComponent, canActivate: [authGuard] },
  { path: 'company-settings', component: CompanySettingsComponent, canActivate: [authGuard] },
  { path: 'portal-dashboard', component: MyDashboardComponent, canActivate: [authGuard] },
  { path: 'portal-orders', component: MyOrdersComponent, canActivate: [authGuard] },
  { path: 'portal-quotes', component: MyQuotesComponent, canActivate: [authGuard] },
  { path: 'portal-shipments', component: MyShipmentsComponent, canActivate: [authGuard] },
  { path: 'portal-invoices', component: MyInvoicesComponent, canActivate: [authGuard] },
  { path: 'portal-messages', component: MyMessagesComponent, canActivate: [authGuard] },
  { path: '**', redirectTo: 'dashboard' },
];
