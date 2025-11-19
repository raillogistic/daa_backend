from django.db import models
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.db import transaction

from django.conf import settings


class Notification(models.Model):
    """Simple in-app notification"""
    
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name=_("Destinataire")
    )
    
    title = models.CharField(max_length=200, verbose_name=_("Titre"))
    message = models.TextField(verbose_name=_("Message"))
    
    # Optional link to related object
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    object_id = models.PositiveIntegerField(null=True, blank=True)
    content_object = GenericForeignKey('content_type', 'object_id')
    
    is_read = models.BooleanField(default=False, verbose_name=_("Lu"))
    read_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Notification")
        verbose_name_plural = _("Notifications")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', '-created_at']),
            models.Index(fields=['recipient', 'is_read']),
        ]

    def __str__(self):
        return f"{self.title} - {self.recipient.username}"

    def mark_as_read(self):
        """Mark notification as read"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])

    @classmethod
    def create_for_user(cls, user, title, message, related_object=None):
        """Create notification for user"""
        notification = cls.objects.create(
            recipient=user,
            title=title,
            message=message,
        )
        
        if related_object:
            notification.content_object = related_object
            notification.save()
        
        return notification

    @classmethod
    def create_for_users(cls, users, title, message, related_object=None):
        """Create notifications for multiple users"""
        notifications = []
        for user in users:
            notif = cls.create_for_user(user, title, message, related_object)
            notifications.append(notif)
        return notifications

    @classmethod
    def get_unread_for_user(cls, user):
        """Get unread notifications for user"""
        return cls.objects.filter(recipient=user, is_read=False)

    @classmethod
    def get_unread_count(cls, user):
        """Get count of unread notifications"""
        return cls.get_unread_for_user(user).count()

    @classmethod
    def mark_all_read_for_user(cls, user):
        """Mark all notifications as read for user"""
        # Get count before update to return accurate number
        queryset = cls.objects.filter(recipient=user, is_read=False)
        count = queryset.count()
        # Update all unread notifications for this user
        queryset.update(
            is_read=True,
            read_at=timezone.now()
        )
        return count


class EmailLog(models.Model):
    """Simple log of sent emails"""
    
    STATUS_CHOICES = [
        ('sent', _('Envoyé')),
        ('failed', _('Échoué')),
    ]
    
    to_email = models.EmailField(verbose_name=_("Destinataire"))
    subject = models.CharField(max_length=200, verbose_name=_("Sujet"))
    body = models.TextField(verbose_name=_("Corps"))
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='sent',
        verbose_name=_("Statut")
    )
    error_message = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Log d'email")
        verbose_name_plural = _("Logs d'emails")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.subject} - {self.to_email}"


class NotificationTemplate(models.Model):
    """Email notification templates for different document types and notification types"""
    
    DOCUMENT_TYPE_CHOICES = [
        ('purchase_request', _('Demande d\'Achat')),
        ('purchase_order', _('Bon de Commande')),
        ('payment_request', _('Demande de Paiement')),
    ]
    
    NOTIFICATION_TYPE_CHOICES = [
        ('approval_request', _('Demande d\'Approbation')),
        ('approval_complete', _('Approbation Complète')),
        ('rejection', _('Rejet')),
    ]
    
    name = models.CharField(
        max_length=200,
        verbose_name=_("Nom du template"),
        help_text=_("Nom descriptif du template")
    )
    
    document_type = models.CharField(
        max_length=50,
        choices=DOCUMENT_TYPE_CHOICES,
        verbose_name=_("Type de document")
    )
    
    notification_type = models.CharField(
        max_length=50,
        choices=NOTIFICATION_TYPE_CHOICES,
        verbose_name=_("Type de notification")
    )
    
    subject = models.CharField(
        max_length=500,
        verbose_name=_("Sujet"),
        help_text=_("Sujet de l'email. Utilisez {{variable}} pour les variables dynamiques.")
    )
    
    body = models.TextField(
        verbose_name=_("Corps du message"),
        help_text=_("Corps de l'email. Utilisez {{variable}} pour les variables dynamiques.")
    )
    
    active = models.BooleanField(
        default=False,
        verbose_name=_("Actif"),
        help_text=_("Seul le template actif sera utilisé pour ce type de document et notification")
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Description"),
        help_text=_("Description du template et des variables disponibles")
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_notification_templates',
        verbose_name=_("Créé par")
    )
    
    class Meta:
        verbose_name = _("Template de notification")
        verbose_name_plural = _("Templates de notification")
        ordering = ['document_type', 'notification_type', 'name']
        indexes = [
            models.Index(fields=['document_type', 'notification_type', 'active']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_document_type_display()} - {self.get_notification_type_display()})"
    
    def clean(self):
        """Ensure only one active template per document_type and notification_type"""
        from django.core.exceptions import ValidationError
        
        if self.active:
            # Check if there's another active template for the same document_type and notification_type
            existing = NotificationTemplate.objects.filter(
                document_type=self.document_type,
                notification_type=self.notification_type,
                active=True
            ).exclude(pk=self.pk if self.pk else None)
            
            if existing.exists():
                raise ValidationError(
                    _("Un template actif existe déjà pour ce type de document et ce type de notification. "
                      "Désactivez d'abord le template existant.")
                )
    
    @transaction.atomic
    def save(self, *args, **kwargs):
        """
        Override save to ensure only one template is active per document_type and notification_type.
        When a template is set as active, all other templates with the same
        document_type and notification_type are automatically set to inactive.
        """
        # If this template is being set to active, deactivate all others
        if self.active:
            # Create a filter for other templates with the same document_type and notification_type
            filter_kwargs = {
                'document_type': self.document_type,
                'notification_type': self.notification_type,
                'active': True
            }
            
            # Exclude this instance if it exists (has pk)
            queryset = NotificationTemplate.objects.filter(**filter_kwargs)
            if self.pk:
                queryset = queryset.exclude(pk=self.pk)
            
            # Deactivate all other active templates with the same document_type and notification_type
            queryset.update(active=False)
        
        self.full_clean()
        super().save(*args, **kwargs)
    
    @classmethod
    def get_active_template(cls, document_type, notification_type):
        """Get the active template for a document type and notification type"""
        try:
            return cls.objects.get(
                document_type=document_type,
                notification_type=notification_type,
                active=True
            )
        except cls.DoesNotExist:
            return None
    
    def render(self, context):
        """Render the template with the given context using simple string substitution"""
        import re
        
        def render_template(template_string, ctx):
            """Render a template string by replacing {{variable}} with values from context"""
            if not template_string:
                return ''
            
            result = template_string
            # Replace all {{variable}} patterns with their values
            # Pattern matches {{variable_name}} where variable_name can contain letters, numbers, and underscores
            pattern = r'\{\{(\w+)\}\}'
            
            def replace_match(match):
                var_name = match.group(1)
                value = ctx.get(var_name, '')
                # Convert to string and handle None
                return str(value) if value is not None else ''
            
            result = re.sub(pattern, replace_match, result)
            return result
        
        # Ensure all context values are strings or handle None
        safe_context = {}
        for key, value in context.items():
            safe_context[key] = value if value is not None else ''
        
        rendered_subject = render_template(self.subject, safe_context)
        rendered_body = render_template(self.body, safe_context)
        
        return {
            'subject': rendered_subject,
            'body': rendered_body
        }


