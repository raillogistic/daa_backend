"""
Serializers for notifications app
Updated to match actual models: Notification and EmailLog
"""

from .models import Notification, EmailLog, NotificationTemplate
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


class NotificationTemplateSerializer(ModelPropertiesMixin):
    """
    Serializer for NotificationTemplate model
    """
    document_type_display = serializers.CharField(source='get_document_type_display', read_only=True)
    notification_type_display = serializers.CharField(source='get_notification_type_display', read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = NotificationTemplate
        fields = '__all__'
        properties = []
        read_only_fields = ('id', 'created_at', 'updated_at')
        
        expandable_fields = {
            'created_by': ('apps.authentication.serializers.UserSerializer', {'many': False}),
        }
    
    def validate(self, attrs):
        """Validate that only one active template exists per document_type and notification_type"""
        document_type = attrs.get('document_type') or (self.instance.document_type if self.instance else None)
        notification_type = attrs.get('notification_type') or (self.instance.notification_type if self.instance else None)
        active = attrs.get('active', False)
        
        if active and document_type and notification_type:
            existing = NotificationTemplate.objects.filter(
                document_type=document_type,
                notification_type=notification_type,
                active=True
            ).exclude(pk=self.instance.pk if self.instance else None)
            
            if existing.exists():
                raise serializers.ValidationError(
                    "Un template actif existe déjà pour ce type de document et ce type de notification. "
                    "Désactivez d'abord le template existant."
                )
        
        return attrs
    
    def create(self, validated_data):
        """Set created_by to current user"""
        request = self.context.get('request')
        if request and request.user:
            validated_data['created_by'] = request.user
        return super().create(validated_data)


