"""
Auto-generated views for references app
Generated on: 2025-11-02 11:14:22
"""

from .serializers import * 
from .models import * 
from .filters import * 
from apps.authentication.models import CustomUser
from rest_framework.permissions import IsAuthenticated
from rest_framework import viewsets, status
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_flex_fields import is_expanded



class SecteurActiviteViewSet(viewsets.ModelViewSet):
    """
    API endpoint for SecteurActivite model
    """
    queryset = SecteurActivite.objects.all()
    serializer_class = SecteurActiviteSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['id', 'name']
    ordering = ['name']


class SupplierViewSet(viewsets.ModelViewSet):
    """
    API endpoint for Supplier model
    """
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = SupplierFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']

    @action(detail=True, methods=['get'], url_path='history')
    def history(self, request, pk=None):
        """
        Get supplier history with spending breakdown by category per year
        """
        supplier = self.get_object()
        history_data = supplier.get_history_with_spending_by_category_per_year()
        return Response(history_data, status=status.HTTP_200_OK)


class UserReferenceViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoint for User references - returns id and desc only
    Used for dropdowns and selects in forms
    """
    queryset = CustomUser.objects.filter(is_active=True)
    serializer_class = UserReferenceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['username', 'first_name', 'last_name', 'email']
    ordering_fields = ['id', 'username', 'first_name', 'last_name']
    ordering = ['last_name', 'first_name']


class SupplierContactViewSet(viewsets.ModelViewSet):
    """
    API endpoint for SupplierContact model
    """
    queryset = SupplierContact.objects.all()
    serializer_class = SupplierContactSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['name', 'email', 'phone', 'position']
    ordering_fields = ['id', 'name', 'is_primary', 'created_at']
    ordering = ['-is_primary', 'name']

    def get_queryset(self):
        queryset = SupplierContact.objects.all()
        
        # Filter by supplier if provided
        supplier_id = self.request.query_params.get('supplier')
        if supplier_id:
            queryset = queryset.filter(supplier_id=supplier_id)
        
        if is_expanded(self.request, 'supplier'):
            queryset = queryset.select_related('supplier')
        
        return queryset


class SupplierAttachmentViewSet(viewsets.ModelViewSet):
    """
    API endpoint for SupplierAttachment model
    """
    queryset = SupplierAttachment.objects.all()
    serializer_class = SupplierAttachmentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['title', 'filename']
    ordering_fields = ['id', 'uploaded_at']
    ordering = ['-uploaded_at']

    def get_queryset(self):
        queryset = SupplierAttachment.objects.all()
        
        # Filter by supplier if provided
        supplier_id = self.request.query_params.get('supplier')
        if supplier_id:
            queryset = queryset.filter(supplier_id=supplier_id)
        
        if is_expanded(self.request, 'supplier'):
            queryset = queryset.select_related('supplier')
        
        if is_expanded(self.request, 'uploaded_by'):
            queryset = queryset.select_related('uploaded_by')
        
        return queryset
    
    def perform_create(self, serializer):
        """Set uploaded_by to current user"""
        serializer.save(uploaded_by=self.request.user)


class DynamicStatusViewSet(viewsets.ModelViewSet):
    """
    API endpoint for DynamicStatus
    Used for dropdowns and selects in forms
    """
    queryset = DynamicStatus.objects.all()
    serializer_class = DynamicStatusSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = DynamicStatusFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['name']
    ordering_fields = ['id', 'name']
    ordering = ['name']