"""
Auto-generated URL configuration for workflow app
Generated on: 2025-11-02 11:14:28
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import WorkflowTemplateViewSet, WorkflowStepViewSet, ApprovalInstanceViewSet, ApprovalHistoryViewSet, InterimViewSet


app_name = 'workflow'

router = DefaultRouter()

# Register viewsets
router.register(r'workflow-template', WorkflowTemplateViewSet, basename='workflow-template')
router.register(r'workflow-step', WorkflowStepViewSet, basename='workflow-step')
router.register(r'approval-instance', ApprovalInstanceViewSet, basename='approval-instance')
router.register(r'approval-history', ApprovalHistoryViewSet, basename='approval-history')
router.register(r'interim', InterimViewSet, basename='interim')

urlpatterns = [
    path('', include(router.urls)),
]
