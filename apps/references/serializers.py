"""
Auto-generated serializers for references app
Generated on: 2025-11-02 11:14:22
"""

from .models import *
from src.utils import ModelPropertiesMixin
from apps.authentication.models import CustomUser



class SupplierSerializer(ModelPropertiesMixin):
    class Meta:
        model = Supplier
        fields = '__all__'
        properties = ['desc']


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