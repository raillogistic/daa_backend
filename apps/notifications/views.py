"""
Auto-generated views for notifications app
Generated on: 2025-11-02 11:15:22
"""

from .serializers import * 
from .models import * 
from .filters import *
from rest_framework.views import APIView
from django.utils import timezone 
from rest_framework.permissions import IsAuthenticated
from rest_framework import viewsets, status
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_flex_fields import is_expanded
from django.db import transaction



class NotificationViewSet(viewsets.ModelViewSet):
    """
    API endpoint for Notification model
    """
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = NotificationFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


    def get_queryset(self):
        """Filter notifications to only show user's own notifications"""
        queryset = Notification.objects.all()
        
        # Filter to only show notifications for the current user
        if not self.request.user.is_staff:
            queryset = queryset.filter(recipient=self.request.user)
        
        # Optimize queries if expanding related fields
        if is_expanded(self.request, 'recipient'):
            queryset = queryset.select_related('recipient') 

        if is_expanded(self.request, 'content_type'):
            queryset = queryset.select_related('content_type') 

        return queryset
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def mark_read(self, request, pk=None):
        """Mark notification as read"""
        notification = self.get_object()
        # Ensure user can only mark their own notifications as read
        if notification.recipient != request.user and not request.user.is_staff:
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        notification.mark_as_read()
        return Response({'message': 'Notification marked as read'})
    
    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def mark_all_read(self, request):
        """Mark all notifications as read for current user"""
        count = Notification.mark_all_read_for_user(request.user)
        return Response({'message': f'{count} notifications marked as read'})
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def unread_count(self, request):
        """Get count of unread notifications"""
        count = Notification.get_unread_count(request.user)
        return Response({'unread_count': count})



class EmailLogViewSet(viewsets.ModelViewSet):
    """
    API endpoint for EmailLog model
    """
    queryset = EmailLog.objects.all()
    serializer_class = EmailLogSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = EmailLogFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


    def get_queryset(self):
        """Filter email logs - admins can see all, regular users see only their own"""
        queryset = EmailLog.objects.all()
        # Admins can see all, regular users see only their own
        if not self.request.user.is_staff:
            queryset = queryset.filter(to_email=self.request.user.email)
        return queryset


class NotificationTemplateViewSet(viewsets.ModelViewSet):
    """
    API endpoint for NotificationTemplate model
    """
    queryset = NotificationTemplate.objects.all()
    serializer_class = NotificationTemplateSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = NotificationTemplateFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['name', 'subject', 'body', 'description']
    ordering_fields = ['id', 'name', 'document_type', 'notification_type', 'active', 'created_at']
    ordering = ['-id']
    
    def get_queryset(self):
        """Filter templates - only staff can manage templates"""
        queryset = NotificationTemplate.objects.all()
        
        # Only staff can manage templates
        if not self.request.user.is_staff:
            queryset = queryset.none()
        
        # Optimize queries if expanding related fields
        if is_expanded(self.request, 'created_by'):
            queryset = queryset.select_related('created_by')
        
        return queryset
    
    def get_serializer_context(self):
        """Add request to serializer context"""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def set_active(self, request, pk=None):
        """Set notification template as active (deactivates other templates with same document_type and notification_type)"""
        instance = self.get_object()
        
        try:
            with transaction.atomic():
                instance.active = True
                instance.save()  # This will trigger the save() logic to deactivate others
            return Response({
                'message': 'Template défini comme actif avec succès',
                'status': 'success'
            })
        except Exception as e:
            return Response({
                'error': f'Erreur lors de l\'activation: {str(e)}',
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def available_variables(self, request):
        """Get list of available variables for templates"""
        variables = {
            'purchase_request': {
                'approval_request': [
                    '{{approver_name}}', '{{approver_email}}', '{{document_reference}}',
                    '{{document_title}}', '{{creator_name}}', '{{creator_email}}',
                    '{{department_name}}', '{{supplier_name}}', '{{step_name}}',
                    '{{document_url}}'
                ],
                'approval_complete': [
                    '{{document_reference}}', '{{document_title}}', '{{creator_name}}',
                    '{{creator_email}}', '{{department_name}}', '{{supplier_name}}',
                    '{{document_url}}'
                ],
                'rejection': [
                    '{{document_reference}}', '{{document_title}}', '{{creator_name}}',
                    '{{creator_email}}', '{{rejector_name}}', '{{rejection_reason}}',
                    '{{document_url}}'
                ]
            },
            'purchase_order': {
                'approval_request': [
                    '{{approver_name}}', '{{approver_email}}', '{{document_reference}}',
                    '{{order_number}}', '{{document_title}}', '{{creator_name}}',
                    '{{creator_email}}', '{{department_name}}', '{{supplier_name}}',
                    '{{step_name}}', '{{document_url}}'
                ],
                'approval_complete': [
                    '{{document_reference}}', '{{order_number}}', '{{document_title}}',
                    '{{creator_name}}', '{{creator_email}}', '{{department_name}}',
                    '{{supplier_name}}', '{{document_url}}'
                ],
                'rejection': [
                    '{{document_reference}}', '{{order_number}}', '{{document_title}}',
                    '{{creator_name}}', '{{creator_email}}', '{{rejector_name}}',
                    '{{rejection_reason}}', '{{document_url}}'
                ]
            }
        }
        return Response(variables)