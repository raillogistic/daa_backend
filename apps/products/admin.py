from django.contrib import admin
from .models import (
    DocumentType, ProductCategory, CategoryDocument,
    DocumentSignatureTemplate, DocumentSignature
)


@admin.register(DocumentType)
class DocumentTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'is_invoice', 'is_required_in_paiement_request']
    list_filter = ['is_invoice', 'is_required_in_paiement_request']
    search_fields = ['name', 'code']
    ordering = ['name']
    
    fieldsets = (
        ('Informations Générales', {
            'fields': ('name', 'code', 'description')
        }),
        ('Configuration pour Demandes de Paiement', {
            'fields': ('is_invoice', 'is_required_in_paiement_request'),
            'description': 'Configuration spécifique pour les demandes de paiement'
        }),
    )


class CategoryDocumentInline(admin.TabularInline):
    """Inline admin for managing required documents for a category"""
    model = CategoryDocument
    extra = 1
    fields = ['document_type', 'required', 'order']


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'reference', 'spending_limit']
    list_filter = ['created_at']
    search_fields = ['name', 'reference']
    ordering = ['name']
    inlines = [CategoryDocumentInline]
    # Note: filter_horizontal cannot be used with ManyToManyField that has a custom 'through' model
    # The relationship is managed through CategoryDocumentInline instead


@admin.register(CategoryDocument)
class CategoryDocumentAdmin(admin.ModelAdmin):
    list_display = ['category', 'document_type', 'required', 'order']
    list_filter = ['required', 'category']
    ordering = ['category', 'order']


class DocumentSignatureInline(admin.TabularInline):
    """Inline admin for managing signatures within a template"""
    model = DocumentSignature
    extra = 1
    fields = ['label', 'order']
    ordering = ['order']


@admin.register(DocumentSignatureTemplate)
class DocumentSignatureTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'document_type', 'active', 'signatures_count', 'created_at']
    list_filter = ['active', 'document_type', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['document_type', '-active', 'name']
    inlines = [DocumentSignatureInline]
    
    fieldsets = (
        ('Informations Générales', {
            'fields': ('document_type', 'name', 'active', 'description')
        }),
    )
    
    def signatures_count(self, obj):
        """Display number of signatures in this template"""
        return obj.signatures.count()
    signatures_count.short_description = 'Nombre de signatures'


@admin.register(DocumentSignature)
class DocumentSignatureAdmin(admin.ModelAdmin):
    list_display = ['label', 'template', 'order', 'created_at']
    list_filter = ['template__document_type', 'template', 'created_at']
    search_fields = ['label', 'template__name']
    ordering = ['template', 'order', 'label']
    
    def get_queryset(self, request):
        """Optimize queryset"""
        qs = super().get_queryset(request)
        return qs.select_related('template')
