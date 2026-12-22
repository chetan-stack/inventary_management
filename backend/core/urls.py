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

urlpatterns = [
    path('me/', views.MeView.as_view(), name='me'),
    path('inventory-check/', views.InventoryCheckView.as_view(), name='inventory-check'),
    path('shop-floor/', views.ShopFloorBoardView.as_view(), name='shop-floor'),
    path('delivery-progress/', views.DeliveryProgressView.as_view(), name='delivery-progress'),
    path('', include(router.urls)),
]
