"""
Utility functions for notifications
"""
from django.contrib.auth.models import User
from .models import Notification
from django.conf import settings


def get_unread_count(user):
    """Get count of unread notifications for user"""
    return Notification.objects.for_user(user).unread().count()


def get_unread_notifications(user, limit=10):
    """Get recent unread notifications for user"""
    return Notification.objects.for_user(user).unread().order_by('-created_at')[:limit]


def mark_all_as_read(user):
    """Mark all notifications as read for user"""
    return Notification.objects.for_user(user).mark_all_as_read()


def get_notifications_summary(user):
    """Get notification summary for user"""
    notifications = Notification.objects.for_user(user)
    
    return {
        'total': notifications.count(),
        'unread': notifications.unread().count(),
        'urgent': notifications.unread().urgent().count(),
        'high_priority': notifications.unread().high_priority().count(),
    }
