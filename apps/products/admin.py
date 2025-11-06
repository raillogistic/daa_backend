from django.contrib import admin
from .models import DocumentType, ProductCategory, CategoryDocument


@admin.register(DocumentType)
class DocumentTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'active']
    list_filter = ['active']
    search_fields = ['name', 'code']
    ordering = ['name']


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'spending_limit', 'active']
    list_filter = ['active', 'created_at']
    search_fields = ['name', 'code']
    ordering = ['name']
    filter_horizontal = ['required_documents']


@admin.register(CategoryDocument)
class CategoryDocumentAdmin(admin.ModelAdmin):
    list_display = ['category', 'document_type', 'required', 'order']
    list_filter = ['required', 'category']
    ordering = ['category', 'order']
