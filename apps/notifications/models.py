from django.db import models
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.utils.translation import gettext_lazy as _
from django.utils import timezone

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
        return cls.objects.filter(
            recipient=user, 
            is_read=False
        ).update(
            is_read=True,
            read_at=timezone.now()
        )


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


