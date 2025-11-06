from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.notifications'
    verbose_name = 'Notifications'

    def ready(self):
        """Register signals when app is ready"""
        import apps.notifications.signals
        apps.notifications.signals.connect_purchase_signals()
