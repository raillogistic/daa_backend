"""
Auto-generated URL configuration for references app
Generated on: 2025-11-02 11:14:22
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import SupplierViewSet, UserReferenceViewSet, DynamicStatusViewSet


app_name = 'references'

router = DefaultRouter()

# Register viewsets
router.register(r'supplier', SupplierViewSet, basename='supplier')
router.register(r'user', UserReferenceViewSet, basename='user')
router.register(r'dynamic-status', DynamicStatusViewSet, basename='dynamic-status')

urlpatterns = [
    path('', include(router.urls)),
]
