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