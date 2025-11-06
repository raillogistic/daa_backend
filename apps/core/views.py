"""
Auto-generated views for core app
Generated on: 2025-11-02 11:11:29
"""

from .serializers import * 
from .models import * 
from .filters import * 
from rest_framework.permissions import IsAuthenticated
from rest_framework import viewsets, status
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_flex_fields import is_expanded



class DepartmentViewSet(viewsets.ModelViewSet):
    """
    API endpoint for Department model
    """
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = DepartmentFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


    def get_queryset(self):
        queryset = Department.objects.all()
        if is_expanded(self.request, 'manager'):
            queryset = queryset.select_related('manager')  # use prefetch_related instead of select_related in case of multiple records


        return queryset


class CompanySettingsViewSet(viewsets.ModelViewSet):
    """
    API endpoint for CompanySettings model
    """
    queryset = CompanySettings.objects.all()
    serializer_class = CompanySettingsSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = CompanySettingsFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


