"""
Auto-generated serializers for references app
Generated on: 2025-11-02 11:14:22
"""

from .models import *
from src.utils import ModelPropertiesMixin
from apps.authentication.models import CustomUser



class SecteurActiviteSerializer(ModelPropertiesMixin):
    class Meta:
        model = SecteurActivite
        fields = '__all__'
        properties = ['desc']


class SupplierContactSerializer(ModelPropertiesMixin):
    class Meta:
        model = SupplierContact
        fields = '__all__'


class SupplierAttachmentSerializer(ModelPropertiesMixin):
    class Meta:
        model = SupplierAttachment
        fields = '__all__'
        read_only_fields = ('filename', 'uploaded_by', 'uploaded_at')
        extra_kwargs = {
            'filename': {'required': False, 'allow_blank': True},
            'uploaded_by': {'required': False},
        }
        
        expandable_fields = {
            'supplier': ('apps.references.serializers.SupplierSerializer', {'many': False}),
            'uploaded_by': ('apps.authentication.serializers.UserSerializer', {'many': False}),
        }
    
    def validate(self, attrs):
        """Override validate to ensure filename and uploaded_by are not required"""
        attrs.pop('filename', None)
        attrs.pop('uploaded_by', None)
        return attrs
    
    def create(self, validated_data):
        """
        Override create to set filename and uploaded_by automatically
        """
        if 'file' in validated_data and not validated_data.get('filename'):
            validated_data['filename'] = validated_data['file'].name
        
        return super().create(validated_data)


class SupplierSerializer(ModelPropertiesMixin):
    class Meta:
        model = Supplier
        fields = '__all__'
        properties = ['desc']
        
        expandable_fields = {
            'secteur_activite': ('apps.references.serializers.SecteurActiviteSerializer', {'many': True}),
            'contacts': ('apps.references.serializers.SupplierContactSerializer', {'many': True}),
            'attachments': ('apps.references.serializers.SupplierAttachmentSerializer', {'many': True}),
        }


class UserReferenceSerializer(ModelPropertiesMixin):
    """Serializer for User references - returns id and desc only"""
    class Meta:
        model = CustomUser
        fields = ['id']
        properties = ['desc']


class DynamicStatusSerializer(ModelPropertiesMixin):
    class Meta:
        model = DynamicStatus
        fields = '__all__'
        properties = ['desc']