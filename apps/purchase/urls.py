"""
Auto-generated URL configuration for purchase app
Generated on: 2025-11-02 11:13:25
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import PurchaseRequestViewSet, PurchaseRequestLineViewSet, RequestAttachmentViewSet, PurchaseOrderViewSet, PurchaseOrderLineViewSet, OrderAttachmentViewSet, DeliveryConfirmationViewSet, DeliveryNoteViewSet, PaymentRequestViewSet, PaymentRequestAttachmentViewSet


app_name = 'purchase'

router = DefaultRouter()

# Register viewsets
router.register(r'purchase-request', PurchaseRequestViewSet, basename='purchase-request')
router.register(r'purchase-request-line', PurchaseRequestLineViewSet, basename='purchase-request-line')
router.register(r'request-attachment', RequestAttachmentViewSet, basename='request-attachment')
router.register(r'purchase-order', PurchaseOrderViewSet, basename='purchase-order')
router.register(r'purchase-order-line', PurchaseOrderLineViewSet, basename='purchase-order-line')
router.register(r'order-attachment', OrderAttachmentViewSet, basename='order-attachment')
router.register(r'delivery-confirmation', DeliveryConfirmationViewSet, basename='delivery-confirmation')
router.register(r'delivery-note', DeliveryNoteViewSet, basename='delivery-note')
router.register(r'payment-request', PaymentRequestViewSet, basename='payment-request')
router.register(r'payment-request-attachment', PaymentRequestAttachmentViewSet, basename='payment-request-attachment')

urlpatterns = [
    path('', include(router.urls)),
]
