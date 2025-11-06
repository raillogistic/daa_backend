"""
Auto-generated views for products app
Generated on: 2025-11-02 11:14:15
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



class DocumentTypeViewSet(viewsets.ModelViewSet):
    """
    API endpoint for DocumentType model
    """
    queryset = DocumentType.objects.all()
    serializer_class = DocumentTypeSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = DocumentTypeFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']




class ProductCategoryViewSet(viewsets.ModelViewSet):
    """
    API endpoint for ProductCategory model
    """
    queryset = ProductCategory.objects.all()
    serializer_class = ProductCategorySerializer
    permission_classes = [IsAuthenticated]
    filterset_class = ProductCategoryFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']




class CategoryDocumentViewSet(viewsets.ModelViewSet):
    """
    API endpoint for CategoryDocument model
    """
    queryset = CategoryDocument.objects.all()
    serializer_class = CategoryDocumentSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = CategoryDocumentFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


    def get_queryset(self):
        queryset = CategoryDocument.objects.all()
        if is_expanded(self.request, 'category'):
            queryset = queryset.select_related('category') 

        if is_expanded(self.request, 'document_type'):
            queryset = queryset.select_related('document_type') 


        return queryset

