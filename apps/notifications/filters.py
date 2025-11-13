"""
Filters for notifications app
Updated to match actual models: Notification and EmailLog
"""

from .models import Notification, EmailLog, NotificationTemplate
from src.utils import generate_filter_set

NotificationFilter = generate_filter_set(Notification)
EmailLogFilter = generate_filter_set(EmailLog)
NotificationTemplateFilter = generate_filter_set(NotificationTemplate)
