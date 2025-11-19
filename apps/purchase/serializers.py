"""
Auto-generated serializers for purchase app
Generated on: 2025-11-02 11:13:25
"""

from .models import *
from src.utils import ModelPropertiesMixin
from rest_framework import serializers




class PurchaseRequestSerializer(ModelPropertiesMixin):
    class Meta:
        model = PurchaseRequest
        fields = '__all__'
        properties = ['total_estimative_price']
        read_only_fields = ('creator',)  # Set automatically from request user
        
        expandable_fields = {
            'creator': ('apps.authentication.serializers.UserSerializer', {'many': False}),
            'department': ('apps.core.serializers.DepartmentSerializer', {'many': False}),
            'workflow': ('apps.workflow.serializers.WorkflowTemplateSerializer', {'many': False}),
            'completion_status': ('apps.references.serializers.DynamicStatusSerializer', {'many': False}),
        }
    
    def create(self, validated_data):
        """Override create to automatically set creator from request user"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['creator'] = request.user
        return super().create(validated_data)



class PurchaseRequestLineSerializer(ModelPropertiesMixin):
    class Meta:
        model = PurchaseRequestLine
        fields = '__all__'
        properties = []
        
        expandable_fields = {
            'request': ('apps.purchase.serializers.PurchaseRequestSerializer', {'many': False}),
        }



class RequestAttachmentSerializer(ModelPropertiesMixin):
    class Meta:
        model = RequestAttachment
        fields = '__all__'
        properties = []
        read_only_fields = ('filename', 'uploaded_by', 'uploaded_at')
        # Mark fields as not required since they're set automatically
        extra_kwargs = {
            'filename': {'required': False, 'allow_blank': True},
            'uploaded_by': {'required': False},
        }
        
        expandable_fields = {
            'request': ('apps.purchase.serializers.PurchaseRequestSerializer', {'many': False}),
            'document_type': ('apps.products.serializers.DocumentTypeSerializer', {'many': False}),
            'uploaded_by': ('apps.authentication.serializers.UserSerializer', {'many': False}),
        }
    
    def validate(self, attrs):
        """Override validate to ensure filename and uploaded_by are not required"""
        # Remove filename and uploaded_by from validation since they're set automatically
        attrs.pop('filename', None)
        attrs.pop('uploaded_by', None)
        return attrs
    
    def create(self, validated_data):
        """Override create to automatically set uploaded_by and filename from request"""
        import os
        request = self.context.get('request')
        
        # Set uploaded_by from request user
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            validated_data['uploaded_by'] = request.user
        
        # Extract filename from file if not provided
        file = validated_data.get('file')
        if file:
            # Get the original filename from the uploaded file
            # Django's InMemoryUploadedFile and TemporaryUploadedFile have 'name' attribute
            if hasattr(file, 'name') and file.name:
                # Extract just the filename, not the full path
                validated_data['filename'] = os.path.basename(file.name)
            # Also try to get filename from request.FILES if available
            elif request and hasattr(request, 'FILES'):
                # If file was uploaded via multipart/form-data, check request.FILES
                uploaded_file = request.FILES.get('file')
                if uploaded_file and hasattr(uploaded_file, 'name'):
                    validated_data['filename'] = os.path.basename(uploaded_file.name)
        
        return super().create(validated_data)



class PurchaseOrderSerializer(ModelPropertiesMixin):
    class Meta:
        model = PurchaseOrder
        fields = '__all__'
        read_only_fields = ('creator',)  # Set automatically from request user
        properties = ['delivery_progress']
        
        expandable_fields = {
            'creator': ('apps.authentication.serializers.UserSerializer', {'many': False}),
            'department': ('apps.core.serializers.DepartmentSerializer', {'many': False}),
            'supplier': ('apps.references.serializers.SupplierSerializer', {'many': False}),
            'purchase_requests': ('apps.purchase.serializers.PurchaseRequestSerializer', {'many': True}),
            'workflow': ('apps.workflow.serializers.WorkflowTemplateSerializer', {'many': False}),
        }
    
    def create(self, validated_data):
        """Override create to automatically set creator from request user"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['creator'] = request.user
        return super().create(validated_data)



class PurchaseOrderLineSerializer(ModelPropertiesMixin):
    class Meta:
        model = PurchaseOrderLine
        fields = '__all__'
        properties = []
        
        expandable_fields = {
            'order': ('apps.purchase.serializers.PurchaseOrderSerializer', {'many': False}),
            'category': ('apps.products.serializers.ProductCategorySerializer', {'many': False}),
        }



class OrderAttachmentSerializer(ModelPropertiesMixin):
    class Meta:
        model = OrderAttachment
        fields = '__all__'
        properties = []
        read_only_fields = ('filename', 'uploaded_by', 'uploaded_at')
        # Mark fields as not required since they're set automatically
        extra_kwargs = {
            'filename': {'required': False, 'allow_blank': True},
            'uploaded_by': {'required': False},
        }
        
        expandable_fields = {
            'order': ('apps.purchase.serializers.PurchaseOrderSerializer', {'many': False}),
            'document_type': ('apps.products.serializers.DocumentTypeSerializer', {'many': False}),
            'uploaded_by': ('apps.authentication.serializers.UserSerializer', {'many': False}),
        }
    
    def validate(self, attrs):
        """Override validate to ensure filename and uploaded_by are not required"""
        # Remove filename and uploaded_by from validation since they're set automatically
        attrs.pop('filename', None)
        attrs.pop('uploaded_by', None)
        return attrs
    
    def create(self, validated_data):
        """Override create to automatically set uploaded_by and filename from request"""
        import os
        request = self.context.get('request')
        
        # Set uploaded_by from request user
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            validated_data['uploaded_by'] = request.user
        
        # Extract filename from file if not provided
        file = validated_data.get('file')
        if file:
            # Get the original filename from the uploaded file
            # Django's InMemoryUploadedFile and TemporaryUploadedFile have 'name' attribute
            if hasattr(file, 'name') and file.name:
                # Extract just the filename, not the full path
                validated_data['filename'] = os.path.basename(file.name)
            # Also try to get filename from request.FILES if available
            elif request and hasattr(request, 'FILES'):
                # If file was uploaded via multipart/form-data, check request.FILES
                uploaded_file = request.FILES.get('file')
                if uploaded_file and hasattr(uploaded_file, 'name'):
                    validated_data['filename'] = os.path.basename(uploaded_file.name)
        
        return super().create(validated_data)



class DeliveryConfirmationSerializer(ModelPropertiesMixin):
    class Meta:
        model = DeliveryConfirmation
        fields = '__all__'
        properties = []
        read_only_fields = ('confirmed_by', 'created_at', 'updated_at')
        
        expandable_fields = {
            'order': ('apps.purchase.serializers.PurchaseOrderSerializer', {'many': False}),
            'line': ('apps.purchase.serializers.PurchaseOrderLineSerializer', {'many': False}),
            'confirmed_by': ('apps.authentication.serializers.UserSerializer', {'many': False}),
        }
    
    def create(self, validated_data):
        """Override create to automatically set confirmed_by from request user"""
        request = self.context.get('request')
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            validated_data['confirmed_by'] = request.user
        return super().create(validated_data)



class DeliveryNoteSerializer(ModelPropertiesMixin):
    class Meta:
        model = DeliveryNote
        fields = '__all__'
        properties = []
        read_only_fields = ('created_by', 'created_at', 'updated_at')
        
        expandable_fields = {
            'order': ('apps.purchase.serializers.PurchaseOrderSerializer', {'many': False}),
            'created_by': ('apps.authentication.serializers.UserSerializer', {'many': False}),
        }
    
    def create(self, validated_data):
        """Override create to automatically set created_by from request user"""
        request = self.context.get('request')
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            validated_data['created_by'] = request.user
        return super().create(validated_data)



class PaymentRequestSerializer(ModelPropertiesMixin):
    class Meta:
        model = PaymentRequest
        fields = '__all__'
        properties = ['total_amount']
        read_only_fields = ('creator',)  # Set automatically from request user
        
        expandable_fields = {
            'creator': ('apps.authentication.serializers.UserSerializer', {'many': False}),
            'supplier': ('apps.references.serializers.SupplierSerializer', {'many': False}),
            'workflow': ('apps.workflow.serializers.WorkflowTemplateSerializer', {'many': False}),
        }
    
    def create(self, validated_data):
        """Override create to automatically set creator from request user"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['creator'] = request.user
        return super().create(validated_data)



class PaymentRequestAttachmentSerializer(ModelPropertiesMixin):
    class Meta:
        model = PaymentRequestAttachment
        fields = '__all__'
        properties = []
        read_only_fields = ('filename', 'uploaded_by', 'uploaded_at')
        # Mark fields as not required since they're set automatically
        extra_kwargs = {
            'filename': {'required': False, 'allow_blank': True},
            'uploaded_by': {'required': False},
        }
        
        expandable_fields = {
            'payment_request': ('apps.purchase.serializers.PaymentRequestSerializer', {'many': False}),
            'uploaded_by': ('apps.authentication.serializers.UserSerializer', {'many': False}),
            'document_type': ('apps.products.serializers.DocumentTypeSerializer', {'many': False}),
        }
    
    def validate(self, attrs):
        """Override validate to ensure filename and uploaded_by are not required"""
        # Remove filename and uploaded_by from validation since they're set automatically
        attrs.pop('filename', None)
        attrs.pop('uploaded_by', None)
        return attrs
    
    def create(self, validated_data):
        """Override create to automatically set uploaded_by and filename from request"""
        import os
        request = self.context.get('request')
        
        # Set uploaded_by from request user
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            validated_data['uploaded_by'] = request.user
        
        # Extract filename from file if not provided
        file = validated_data.get('file')
        if file:
            # Get the original filename from the uploaded file
            # Django's InMemoryUploadedFile and TemporaryUploadedFile have 'name' attribute
            if hasattr(file, 'name') and file.name:
                # Extract just the filename, not the full path
                validated_data['filename'] = os.path.basename(file.name)
            # Also try to get filename from request.FILES if available
            elif request and hasattr(request, 'FILES'):
                # If file was uploaded via multipart/form-data, check request.FILES
                uploaded_file = request.FILES.get('file')
                if uploaded_file and hasattr(uploaded_file, 'name'):
                    validated_data['filename'] = os.path.basename(uploaded_file.name)
        
        return super().create(validated_data)
