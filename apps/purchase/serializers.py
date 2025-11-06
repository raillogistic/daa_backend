"""
Auto-generated serializers for purchase app
Generated on: 2025-11-02 11:13:25
"""

from .models import *
from src.utils import ModelPropertiesMixin




class PurchaseRequestSerializer(ModelPropertiesMixin):
    class Meta:
        model = PurchaseRequest
        fields = '__all__'
        properties = []
        read_only_fields = ('creator',)  # Set automatically from request user
        
        expandable_fields = {
            'creator': ('apps.authentication.serializers.UserSerializer', {'many': False}),
            'department': ('apps.core.serializers.DepartmentSerializer', {'many': False}),
            'workflow': ('apps.workflow.serializers.WorkflowTemplateSerializer', {'many': False}),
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
            'category': ('apps.products.serializers.ProductCategorySerializer', {'many': False}),
        }



class RequestAttachmentSerializer(ModelPropertiesMixin):
    class Meta:
        model = RequestAttachment
        fields = '__all__'
        properties = []
        
        expandable_fields = {
            'request': ('apps.purchase.serializers.PurchaseRequestSerializer', {'many': False}),
            'document_type': ('apps.products.serializers.DocumentTypeSerializer', {'many': False}),
            'uploaded_by': ('apps.authentication.serializers.UserSerializer', {'many': False}),
        }



class PurchaseOrderSerializer(ModelPropertiesMixin):
    class Meta:
        model = PurchaseOrder
        fields = '__all__'
        read_only_fields = ('creator',)  # Set automatically from request user
        properties = []
        
        expandable_fields = {
            'creator': ('apps.authentication.serializers.UserSerializer', {'many': False}),
            'department': ('apps.core.serializers.DepartmentSerializer', {'many': False}),
            'supplier': ('apps.references.serializers.SupplierSerializer', {'many': False}),
            'purchase_request': ('apps.purchase.serializers.PurchaseRequestSerializer', {'many': False}),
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
        
        expandable_fields = {
            'order': ('apps.purchase.serializers.PurchaseOrderSerializer', {'many': False}),
            'document_type': ('apps.products.serializers.DocumentTypeSerializer', {'many': False}),
            'uploaded_by': ('apps.authentication.serializers.UserSerializer', {'many': False}),
        }


