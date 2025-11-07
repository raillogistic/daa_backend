from django.contrib import admin
from .models import DocumentType, ProductCategory, CategoryDocument


@admin.register(DocumentType)
class DocumentTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'active']
    list_filter = ['active']
    search_fields = ['name', 'code']
    ordering = ['name']


class CategoryDocumentInline(admin.TabularInline):
    """Inline admin for managing required documents for a category"""
    model = CategoryDocument
    extra = 1
    fields = ['document_type', 'required', 'order']


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'reference', 'spending_limit', 'active']
    list_filter = ['active', 'created_at']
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
