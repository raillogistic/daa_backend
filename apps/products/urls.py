"""
Auto-generated URL configuration for products app
Generated on: 2025-11-02 11:14:15
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import DocumentTypeViewSet, ProductCategoryViewSet, CategoryDocumentViewSet


app_name = 'products'

router = DefaultRouter()

# Register viewsets
router.register(r'document-type', DocumentTypeViewSet, basename='document-type')
router.register(r'product-category', ProductCategoryViewSet, basename='product-category')
router.register(r'category-document', CategoryDocumentViewSet, basename='category-document')

urlpatterns = [
    path('', include(router.urls)),
]
