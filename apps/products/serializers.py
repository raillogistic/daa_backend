"""
Auto-generated serializers for products app
Generated on: 2025-11-02 11:14:15
"""

from .models import *
from src.utils import ModelPropertiesMixin
from rest_framework import serializers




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


class CategorySpendingLimitSerializer(ModelPropertiesMixin):
    required_documents = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=DocumentType.objects.all(),
        required=False,
        allow_empty=True
    )
    
    class Meta:
        model = CategorySpendingLimit
        fields = '__all__'
        properties = []
        
        expandable_fields = {
            'category': ('apps.products.serializers.ProductCategorySerializer', {'many': False}),
            'required_documents': ('apps.products.serializers.DocumentTypeSerializer', {'many': True}),
        }
    
    def create(self, validated_data):
        """Override create to handle ManyToMany relationship with through model"""
        required_documents = validated_data.pop('required_documents', [])
        instance = super().create(validated_data)
        
        # Create through model instances for each document
        if required_documents:
            for order, document_type in enumerate(required_documents):
                CategorySpendingLimitDocument.objects.create(
                    spending_limit=instance,
                    document_type=document_type,
                    order=order
                )
        
        return instance
    
    def update(self, instance, validated_data):
        """Override update to handle ManyToMany relationship with through model"""
        required_documents = validated_data.pop('required_documents', None)
        instance = super().update(instance, validated_data)
        
        # Update through model instances
        if required_documents is not None:
            # Delete existing through model instances
            CategorySpendingLimitDocument.objects.filter(spending_limit=instance).delete()
            
            # Create new through model instances
            for order, document_type in enumerate(required_documents):
                CategorySpendingLimitDocument.objects.create(
                    spending_limit=instance,
                    document_type=document_type,
                    order=order
                )
        
        return instance


class CategorySpendingLimitDocumentSerializer(ModelPropertiesMixin):
    class Meta:
        model = CategorySpendingLimitDocument
        fields = '__all__'
        properties = []
        
        expandable_fields = {
            'spending_limit': ('apps.products.serializers.CategorySpendingLimitSerializer', {'many': False}),
            'document_type': ('apps.products.serializers.DocumentTypeSerializer', {'many': False}),
        }


class DocumentSignatureSerializer(ModelPropertiesMixin):
    class Meta:
        model = DocumentSignature
        fields = '__all__'
        properties = []
        
        expandable_fields = {
            'template': ('apps.products.serializers.DocumentSignatureTemplateSerializer', {'many': False}),
        }


class DocumentSignatureTemplateSerializer(ModelPropertiesMixin):
    class Meta:
        model = DocumentSignatureTemplate
        fields = '__all__'
        properties = []
        
        expandable_fields = {
            'signatures': ('apps.products.serializers.DocumentSignatureSerializer', {'many': True}),
        }


