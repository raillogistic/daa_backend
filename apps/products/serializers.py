"""
Auto-generated serializers for products app
Generated on: 2025-11-02 11:14:15
"""

from .models import *
from src.utils import ModelPropertiesMixin




class DocumentTypeSerializer(ModelPropertiesMixin):
    class Meta:
        model = DocumentType
        fields = '__all__'
        properties = []
        


class ProductCategorySerializer(ModelPropertiesMixin):
    class Meta:
        model = ProductCategory
        fields = '__all__'
        properties = []
        


class CategoryDocumentSerializer(ModelPropertiesMixin):
    class Meta:
        model = CategoryDocument
        fields = '__all__'
        properties = []
        
        expandable_fields = {
            'category': ('apps.products.serializers.ProductCategorySerializer', {'many': False}),
            'document_type': ('apps.products.serializers.DocumentTypeSerializer', {'many': False}),
        }


