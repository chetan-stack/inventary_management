from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register('customers', views.CustomerViewSet)
router.register('suppliers', views.SupplierViewSet)
router.register('materials', views.MaterialViewSet)
router.register('parts', views.PartViewSet)
router.register('work-centers', views.WorkCenterViewSet)
router.register('purchase-orders', views.PurchaseOrderViewSet)
router.register('quotes', views.QuoteViewSet)
router.register('audit-log', views.AuditLogViewSet)
router.register('inventory', views.InventoryViewSet)
router.register('supplier-orders', views.SupplierOrderViewSet)
router.register('work-orders', views.WorkOrderViewSet)
router.register('outside-process-jobs', views.OutsideProcessJobViewSet)
router.register('inspections', views.InspectionViewSet)
router.register('shipments', views.ShipmentViewSet)
router.register('invoices', views.InvoiceViewSet)
router.register('messages', views.MessageViewSet)
router.register('returns', views.ReturnViewSet)
router.register('notifications', views.NotificationViewSet)
router.register('portal/orders', views.MyOrdersViewSet, basename='portal-orders')
router.register('portal/quotes', views.MyQuotesViewSet, basename='portal-quotes')
router.register('portal/shipments', views.MyShipmentsViewSet, basename='portal-shipments')
router.register('portal/invoices', views.MyInvoicesViewSet, basename='portal-invoices')
router.register('portal/messages', views.MyMessagesViewSet, basename='portal-messages')

urlpatterns = [
    path('me/', views.MeView.as_view(), name='me'),
    path('company-settings/', views.CompanySettingsView.as_view(), name='company-settings'),
    path('inventory-check/', views.InventoryCheckView.as_view(), name='inventory-check'),
    path('shop-floor/', views.ShopFloorBoardView.as_view(), name='shop-floor'),
    path('delivery-progress/', views.DeliveryProgressView.as_view(), name='delivery-progress'),
    path('po-import/parse/', views.POImportParseView.as_view(), name='po-import-parse'),
    path('schedule-suggestions/', views.ScheduleSuggestionsView.as_view(), name='schedule-suggestions'),
    path('', include(router.urls)),
]
