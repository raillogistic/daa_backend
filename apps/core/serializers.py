"""
Auto-generated serializers for core app
Generated on: 2025-11-02 11:11:29
"""

from .models import *
from src.utils import ModelPropertiesMixin




class DepartmentSerializer(ModelPropertiesMixin):
    class Meta:
        model = Department
        fields = '__all__'
        properties = ['desc']
        
        expandable_fields = {
            'manager': ('apps.authentication.serializers.UserSerializer', {'many': False}),
        }


class CompanySettingsSerializer(ModelPropertiesMixin):
    class Meta:
        model = CompanySettings
        fields = '__all__'
        properties = []
        

