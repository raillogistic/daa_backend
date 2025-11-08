"""
Serializers for notifications app
Updated to match actual models: Notification and EmailLog
"""

from .models import Notification, EmailLog
from src.utils import ModelPropertiesMixin
from rest_framework import serializers


class NotificationSerializer(ModelPropertiesMixin):
    """
    Serializer for Notification model
    """
    recipient_username = serializers.CharField(source='recipient.username', read_only=True)
    recipient_full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Notification
        fields = '__all__'
        properties = []
        read_only_fields = ('id', 'created_at', 'read_at')
        
        expandable_fields = {
            'recipient': ('apps.authentication.serializers.UserSerializer', {'many': False}),
        }
    
    def get_recipient_full_name(self, obj):
        """Get full name of recipient"""
        if obj.recipient:
            return f"{obj.recipient.first_name} {obj.recipient.last_name}".strip() or obj.recipient.username
        return None


class EmailLogSerializer(ModelPropertiesMixin):
    """
    Serializer for EmailLog model
    """
    status_display = serializers.SerializerMethodField()
    
    class Meta:
        model = EmailLog
        fields = '__all__'
        properties = []
        read_only_fields = ('id', 'created_at')
    
    def get_status_display(self, obj):
        """Get human-readable status"""
        return obj.get_status_display()


