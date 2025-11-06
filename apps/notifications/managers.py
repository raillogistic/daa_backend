from django.db import models
from django.utils import timezone


class NotificationQuerySet(models.QuerySet):
    """Custom queryset for notifications"""
    
    def unread(self):
        """Get unread notifications"""
        return self.filter(is_read=False, is_archived=False)
    
    def read(self):
        """Get read notifications"""
        return self.filter(is_read=True, is_archived=False)
    
    def archived(self):
        """Get archived notifications"""
        return self.filter(is_archived=True)
    
    def active(self):
        """Get active (non-archived, non-expired) notifications"""
        now = timezone.now()
        return self.filter(
            is_archived=False
        ).filter(
            models.Q(expires_at__isnull=True) | models.Q(expires_at__gt=now)
        )
    
    def for_user(self, user):
        """Get notifications for specific user"""
        return self.filter(recipient=user)
    
    def by_priority(self, priority):
        """Filter by priority level"""
        return self.filter(priority=priority)
    
    def urgent(self):
        """Get urgent notifications"""
        return self.filter(priority=4)
    
    def high_priority(self):
        """Get high priority notifications"""
        return self.filter(priority__gte=3)
    
    def by_event_type(self, event_type):
        """Filter by event type"""
        return self.filter(event_type=event_type)
    
    def mark_all_as_read(self):
        """Mark all notifications in queryset as read"""
        now = timezone.now()
        return self.filter(is_read=False).update(
            is_read=True,
            read_at=now
        )
    
    def archive_all(self):
        """Archive all notifications in queryset"""
        return self.update(is_archived=True)
