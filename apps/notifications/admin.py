from django.contrib import admin
from django.utils.html import format_html
from django.contrib import messages
from .models import Notification, EmailLog


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['title', 'recipient', 'is_read_badge', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['title', 'message', 'recipient__username', 'recipient__email']
    readonly_fields = ['created_at', 'read_at']
    ordering = ['-created_at']
    
    actions = ['mark_as_read_action', 'mark_as_unread_action']
    
    fieldsets = (
        ('Notification', {
            'fields': ('recipient', 'title', 'message')
        }),
        ('Statut', {
            'fields': ('is_read', 'read_at', 'created_at')
        }),
    )
    
    def is_read_badge(self, obj):
        if obj.is_read:
            return format_html(
                '<span style="background-color: green; color: white; '
                'padding: 3px 10px; border-radius: 3px;">Lu</span>'
            )
        return format_html(
            '<span style="background-color: orange; color: white; '
            'padding: 3px 10px; border-radius: 3px;">Non lu</span>'
        )
    is_read_badge.short_description = 'Statut'
    
    @admin.action(description='Marquer comme lu')
    def mark_as_read_action(self, request, queryset):
        count = queryset.filter(is_read=False).count()
        for notif in queryset.filter(is_read=False):
            notif.mark_as_read()
        self.message_user(
            request,
            f"{count} notification(s) marquée(s) comme lue(s)",
            messages.SUCCESS
        )
    
    @admin.action(description='Marquer comme non lu')
    def mark_as_unread_action(self, request, queryset):
        count = queryset.filter(is_read=True).update(
            is_read=False,
            read_at=None
        )
        self.message_user(
            request,
            f"{count} notification(s) marquée(s) comme non lue(s)",
            messages.SUCCESS
        )


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = ['subject', 'to_email', 'status_badge', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['subject', 'to_email', 'body']
    readonly_fields = ['created_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Email', {
            'fields': ('to_email', 'subject', 'body')
        }),
        ('Statut', {
            'fields': ('status', 'error_message', 'created_at')
        }),
    )
    
    def status_badge(self, obj):
        colors = {'sent': 'green', 'failed': 'red'}
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 10px; border-radius: 3px;">{}</span>',
            colors.get(obj.status, 'gray'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Statut'

