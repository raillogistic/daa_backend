"""
Auto-generated URL configuration for notifications app
Generated on: 2025-11-02 11:15:22
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import NotificationViewSet, EmailLogViewSet, NotificationTemplateViewSet


app_name = 'notifications'

router = DefaultRouter()

# Register viewsets
router.register(r'notification', NotificationViewSet, basename='notification')
router.register(r'email-log', EmailLogViewSet, basename='email-log')
router.register(r'notification-template', NotificationTemplateViewSet, basename='notification-template')

urlpatterns = [
    path('', include(router.urls)),
]
