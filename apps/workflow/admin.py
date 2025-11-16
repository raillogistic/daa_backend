from django.contrib import admin
from django.utils.html import format_html
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from .models import WorkflowTemplate, WorkflowStep, ApprovalInstance, ApprovalHistory, Interim


class WorkflowStepInline(admin.TabularInline):
    model = WorkflowStep
    extra = 1
    fields = ['sequence', 'name', 'approver', 'required', 'send_email', 'send_notification', 'active']
    ordering = ['sequence']


@admin.register(WorkflowTemplate)
class WorkflowTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'document_type', 'active', 'step_count']
    list_filter = ['document_type', 'active', 'created_at']
    search_fields = ['name', 'description']
    inlines = [WorkflowStepInline]
    ordering = ['document_type', 'name']
    
    def step_count(self, obj):
        return obj.get_step_count()
    step_count.short_description = "Active Steps"


class ApprovalHistoryInline(admin.TabularInline):
    model = ApprovalHistory
    extra = 0
    fields = ['step', 'approver', 'action', 'action_date', 'notes']
    readonly_fields = ['step', 'approver', 'action', 'action_date', 'notes']
    can_delete = False


@admin.register(ApprovalInstance)
class ApprovalInstanceAdmin(admin.ModelAdmin):
    list_display = ['id', 'document_info', 'workflow', 'current_step_name', 
                    'progress_bar', 'is_complete', 'is_rejected']
    list_filter = ['workflow', 'is_complete', 'is_rejected', 'created_at']
    readonly_fields = ['content_type', 'object_id', 'workflow', 
                       'current_step_sequence', 'is_complete', 'is_rejected', 
                       'created_at', 'updated_at', 'completed_at']
    inlines = [ApprovalHistoryInline]
    ordering = ['-created_at']
    
    actions = ['approve_step_action', 'reject_step_action']
    
    def document_info(self, obj):
        doc = obj.content_object
        if doc:
            ref = getattr(doc, 'order_number', None) or getattr(doc, 'reference', 'N/A')
            return format_html('<strong>{}</strong><br/>{}', type(doc).__name__, ref)
        return "N/A"
    document_info.short_description = 'Document'
    
    def current_step_name(self, obj):
        step = obj.get_current_step()
        return step.name if step else "Complete" if obj.is_complete else "Not Started"
    current_step_name.short_description = 'Current Step'
    
    def progress_bar(self, obj):
        progress = obj.get_progress_percentage()
        color = 'green' if obj.is_complete else 'orange' if progress > 0 else 'gray'
        return format_html(
            '<div style="width:100px; background-color:#f0f0f0; border-radius:3px;">'
            '<div style="width:{}px; height:20px; background-color:{}; '
            'border-radius:3px; text-align:center; color:white;">{}</div>'
            '</div>',
            progress,
            color,
            f'{progress}%'
        )
    progress_bar.short_description = 'Progress'
    
    @admin.action(description='Approve current step')
    def approve_step_action(self, request, queryset):
        """Approve current step for selected approval instances"""
        success_count = 0
        
        for instance in queryset.filter(is_complete=False, is_rejected=False):
            try:
                with transaction.atomic():
                    instance.approve_current_step(
                        request.user, 
                        notes="Approved via admin"
                    )
                    success_count += 1
            except Exception as e:
                messages.error(request, f"Error approving {instance.id}: {str(e)}")
        
        if success_count:
            messages.success(request, f"{success_count} step(s) approved")
    
    @admin.action(description='Reject current step')
    def reject_step_action(self, request, queryset):
        """Reject current step for selected approval instances"""
        messages.info(request, "Please use the detail page to provide rejection reason")


@admin.register(ApprovalHistory)
class ApprovalHistoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'approval_instance', 'step', 'approver', 
                    'action_badge', 'action_date']
    list_filter = ['action', 'step__workflow', 'action_date']
    search_fields = ['approver__username', 'notes']
    readonly_fields = ['approval_instance', 'step', 'approver', 'action', 
                       'action_date', 'created_at']
    ordering = ['-created_at']
    
    def action_badge(self, obj):
        colors = {
            'pending': 'gray',
            'approved': 'green',
            'rejected': 'red',
        }
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 10px; border-radius: 3px;">{}</span>',
            colors.get(obj.action, 'gray'),
            obj.get_action_display()
        )
    action_badge.short_description = 'Action'


@admin.register(Interim)
class InterimAdmin(admin.ModelAdmin):
    list_display = ['id', 'department', 'acting_user', 'start_date', 
                    'end_date', 'status_badge', 'active', 'created_at']
    list_filter = ['active', 'department', 'start_date', 'end_date', 'created_at']
    search_fields = ['department__name', 'acting_user__username', 
                     'acting_user__first_name', 'acting_user__last_name', 'notes']
    readonly_fields = ['created_at', 'updated_at', 'created_by']
    fieldsets = (
        ('Informations de base', {
            'fields': ('department', 'acting_user', 'active')
        }),
        ('Période', {
            'fields': ('start_date', 'end_date')
        }),
        ('Informations supplémentaires', {
            'fields': ('notes',)
        }),
        ('Métadonnées', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    ordering = ['-start_date', 'department']
    date_hierarchy = 'start_date'
    
    def status_badge(self, obj):
        """Display current status of the interim"""
        today = timezone.now().date()
        
        if not obj.active:
            color = 'gray'
            text = 'Inactif'
        elif today < obj.start_date:
            color = 'blue'
            text = 'À venir'
        elif obj.start_date <= today <= obj.end_date:
            color = 'green'
            text = 'Actif'
        else:
            color = 'red'
            text = 'Expiré'
        
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 10px; border-radius: 3px; font-weight: bold;">{}</span>',
            color,
            text
        )
    status_badge.short_description = 'Statut'
    
    def save_model(self, request, obj, form, change):
        """Set created_by to current user if creating new interim"""
        if not change:  # If creating new object
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
