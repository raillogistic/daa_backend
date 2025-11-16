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
from django.db import transaction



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


class CategorySpendingLimitViewSet(viewsets.ModelViewSet):
    """
    API endpoint for CategorySpendingLimit model
    """
    queryset = CategorySpendingLimit.objects.all()
    serializer_class = CategorySpendingLimitSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = None  # Will be auto-generated if needed
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id', 'amount_threshold']
    ordering = ['category', 'amount_threshold']

    def get_queryset(self):
        queryset = CategorySpendingLimit.objects.all()
        if is_expanded(self.request, 'category'):
            queryset = queryset.select_related('category')
        if is_expanded(self.request, 'required_documents'):
            queryset = queryset.prefetch_related('required_documents')
        return queryset


class CategorySpendingLimitDocumentViewSet(viewsets.ModelViewSet):
    """
    API endpoint for CategorySpendingLimitDocument model
    """
    queryset = CategorySpendingLimitDocument.objects.all()
    serializer_class = CategorySpendingLimitDocumentSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = None  # Will be auto-generated if needed
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id', 'order']
    ordering = ['spending_limit', 'order']

    def get_queryset(self):
        queryset = CategorySpendingLimitDocument.objects.all()
        if is_expanded(self.request, 'spending_limit'):
            queryset = queryset.select_related('spending_limit')
        if is_expanded(self.request, 'document_type'):
            queryset = queryset.select_related('document_type')
        return queryset


class DocumentSignatureTemplateViewSet(viewsets.ModelViewSet):
    """
    API endpoint for DocumentSignatureTemplate model
    """
    queryset = DocumentSignatureTemplate.objects.all()
    serializer_class = DocumentSignatureTemplateSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = None  # Will be auto-generated if needed
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['id', 'name', 'active', 'created_at']
    ordering = ['document_type', '-active', 'name']

    def get_queryset(self):
        queryset = DocumentSignatureTemplate.objects.all()
        if is_expanded(self.request, 'signatures'):
            queryset = queryset.prefetch_related('signatures')
        return queryset

    @action(detail=True, methods=['post'], url_path='clone')
    def clone(self, request, pk=None):
        """
        Clone a signature template and all its associated signatures.
        The cloned template will have "(Copie)" appended to its name and will be inactive.
        """
        try:
            original_template = self.get_object()
            
            with transaction.atomic():
                # Clone the template
                cloned_template = DocumentSignatureTemplate.objects.create(
                    document_type=original_template.document_type,
                    name=f"{original_template.name} (Copie)",
                    active=False,  # Cloned templates are inactive by default
                    description=original_template.description
                )
                
                # Clone all signatures
                for signature in original_template.signatures.all():
                    DocumentSignature.objects.create(
                        template=cloned_template,
                        label=signature.label,
                        order=signature.order
                    )
                
                # Return the cloned template with signatures expanded
                serializer = self.get_serializer(cloned_template)
                return Response({
                    'status': 'success',
                    'message': 'Template cloné avec succès',
                    'data': serializer.data
                }, status=status.HTTP_201_CREATED)
                
        except Exception as e:
            return Response({
                'status': 'error',
                'message': f'Erreur lors du clonage: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)


class DocumentSignatureViewSet(viewsets.ModelViewSet):
    """
    API endpoint for DocumentSignature model
    """
    queryset = DocumentSignature.objects.all()
    serializer_class = DocumentSignatureSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = None  # Will be auto-generated if needed
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['label']
    ordering_fields = ['id', 'order', 'label']
    ordering = ['template', 'order', 'label']

    def get_queryset(self):
        queryset = DocumentSignature.objects.all()
        if is_expanded(self.request, 'template'):
            queryset = queryset.select_related('template')
        return queryset