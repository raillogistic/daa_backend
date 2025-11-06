"""
Auto-generated URL configuration for core app
Generated on: 2025-11-02 11:11:29
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import DepartmentViewSet, CompanySettingsViewSet


app_name = 'core'

router = DefaultRouter()

# Register viewsets
router.register(r'department', DepartmentViewSet, basename='department')
router.register(r'company-settings', CompanySettingsViewSet, basename='company-settings')

urlpatterns = [
    path('', include(router.urls)),
]
