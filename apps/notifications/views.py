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

