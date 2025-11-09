from django.contrib import admin
from django.utils.html import format_html
from django.contrib import messages
from .models import (
    PurchaseRequest, PurchaseRequestLine, RequestAttachment,
    PurchaseOrder, PurchaseOrderLine, OrderAttachment,
    DeliveryConfirmation, DeliveryNote
)


# =============== Purchase Request Line Admin ===============

@admin.register(PurchaseRequestLine)
class PurchaseRequestLineAdmin(admin.ModelAdmin):
    list_display = ['id', 'request', 'sequence', 'product_description', 
                    'quantity', 'unit_price', 'subtotal', 'created_at']
    list_filter = ['created_at']
    search_fields = ['request__reference', 'product_description']
    readonly_fields = ['subtotal', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Informations Générales', {
            'fields': ('request', 'sequence', 'product_description')
        }),
        ('Détails', {
            'fields': ('quantity', 'unit_price', 'subtotal')
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


# =============== Request Attachment Admin ===============

@admin.register(RequestAttachment)
class RequestAttachmentAdmin(admin.ModelAdmin):
    list_display = ['id', 'request', 'document_type', 'filename', 
                    'uploaded_by', 'uploaded_at']
    list_filter = ['document_type', 'uploaded_at']
    search_fields = ['request__reference', 'filename', 'document_type__name', 
                     'uploaded_by__username']
    readonly_fields = ['uploaded_by', 'uploaded_at', 'filename']
    ordering = ['-uploaded_at']
    
    fieldsets = (
        ('Informations Générales', {
            'fields': ('request', 'document_type', 'file', 'filename')
        }),
        ('Métadonnées', {
            'fields': ('uploaded_by', 'uploaded_at')
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        if not change:  # Only set on creation
            obj.uploaded_by = request.user
        super().save_model(request, obj, form, change)


# =============== Purchase Order Line Admin ===============

@admin.register(PurchaseOrderLine)
class PurchaseOrderLineAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'sequence', 'product_description', 
                    'category', 'quantity', 'unit_price', 'subtotal', 'created_at']
    list_filter = ['category', 'tva_enabled', 'created_at']
    search_fields = ['order__order_number', 'order__reference', 'product_description', 
                     'category__name']
    readonly_fields = ['subtotal', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Informations Générales', {
            'fields': ('order', 'sequence', 'product_description', 'category')
        }),
        ('Détails', {
            'fields': ('quantity', 'unit_price', 'subtotal')
        }),
        ('Financier', {
            'fields': ('remise', 'tva_enabled'),
            'classes': ('collapse',)
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


# =============== Order Attachment Admin ===============

@admin.register(OrderAttachment)
class OrderAttachmentAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'document_type', 'filename', 
                    'uploaded_by', 'uploaded_at']
    list_filter = ['document_type', 'uploaded_at']
    search_fields = ['order__order_number', 'order__reference', 'filename', 
                     'document_type__name', 'uploaded_by__username']
    readonly_fields = ['uploaded_by', 'uploaded_at', 'filename']
    ordering = ['-uploaded_at']
    
    fieldsets = (
        ('Informations Générales', {
            'fields': ('order', 'document_type', 'file', 'filename')
        }),
        ('Métadonnées', {
            'fields': ('uploaded_by', 'uploaded_at')
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        if not change:  # Only set on creation
            obj.uploaded_by = request.user
        super().save_model(request, obj, form, change)


# =============== Inline Admins ===============

class PurchaseRequestLineInline(admin.TabularInline):
    model = PurchaseRequestLine
    extra = 1
    fields = ['sequence', 'product_description', 'category', 
              'quantity', 'unit_price', 'subtotal']
    readonly_fields = ['subtotal']


class RequestAttachmentInline(admin.TabularInline):
    model = RequestAttachment
    extra = 1
    fields = ['document_type', 'file', 'uploaded_by', 'notes']
    readonly_fields = ['uploaded_by', 'uploaded_at']


class PurchaseOrderLineInline(admin.TabularInline):
    model = PurchaseOrderLine
    extra = 1
    fields = ['sequence', 'product_description', 'category', 
              'quantity', 'unit_price', 'subtotal']
    readonly_fields = ['subtotal']


class OrderAttachmentInline(admin.TabularInline):
    model = OrderAttachment
    extra = 1
    fields = ['document_type', 'file', 'uploaded_by', 'notes']
    readonly_fields = ['uploaded_by', 'uploaded_at']


# =============== Purchase Request Admin ===============

@admin.register(PurchaseRequest)
class PurchaseRequestAdmin(admin.ModelAdmin):
    list_display = ['reference', 'title', 'creator', 'department', 
                    'status_badge', 'total_amount', 'created_at']
    list_filter = ['status', 'department', 'created_at']
    search_fields = ['reference', 'title', 'creator__username']
    readonly_fields = ['reference', 'status', 'created_at', 'updated_at', 
                       'submitted_at', 'approved_at', 'rejected_at']
    inlines = [PurchaseRequestLineInline, RequestAttachmentInline]
    ordering = ['-created_at']
    
    fieldsets = (
        ('Informations Générales', {
            'fields': ('reference', 'title', 'description', 'notes')
        }),
        ('Informations Complémentaires', {
            'fields': ('delivery_deadline', 'reception_location', 'purchase_source')
        }),
        ('Relations', {
            'fields': ('creator', 'department', 'workflow')
        }),
        ('Statut', {
            'fields': ('status', 'submitted_at', 'approved_at', 'rejected_at')
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['submit_for_approval_action', 'return_to_draft_action', 
               'show_violations_action']
    
    def status_badge(self, obj):
        colors = {
            'draft': 'gray',
            'in_approval': 'orange',
            'approved': 'green',
            'rejected': 'red',
        }
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 10px; border-radius: 3px;">{}</span>',
            colors.get(obj.status, 'gray'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def total_amount(self, obj):
        return f"{obj.get_total_amount():.2f}"
    total_amount.short_description = 'Total Amount'
    
    @admin.action(description='Submit selected requests for approval')
    def submit_for_approval_action(self, request, queryset):
        """Submit requests for approval using model method"""
        result = PurchaseRequest.submit_multiple_for_approval(queryset, request.user)
        
        if result['success']:
            self.message_user(
                request,
                f"{len(result['success'])} request(s) submitted for approval",
                messages.SUCCESS
            )
        
        for req, error in result['errors']:
            self.message_user(
                request,
                f"Error submitting {req.reference}: {error}",
                messages.ERROR
            )
    
    @admin.action(description='Return selected requests to draft')
    def return_to_draft_action(self, request, queryset):
        """Return requests to draft using model method"""
        result = PurchaseRequest.return_multiple_to_draft(queryset, request.user)
        
        if result['success']:
            self.message_user(
                request,
                f"{len(result['success'])} request(s) returned to draft",
                messages.SUCCESS
            )
        
        for req, error in result['errors']:
            self.message_user(
                request,
                f"Error returning {req.reference} to draft: {error}",
                messages.ERROR
            )
    
    @admin.action(description='Show category limit violations')
    def show_violations_action(self, request, queryset):
        """Show violations using model method"""
        report = PurchaseRequest.get_violations_report(queryset)
        
        for item in report:
            req = item['request']
            violations = item['violations']
            
            if violations:
                for cat_id, violation in violations.items():
                    self.message_user(
                        request,
                        f"{req.reference} - {violation['category'].name}: "
                        f"{violation['total_amount']:.2f} exceeds limit of "
                        f"{violation['limit']:.2f}",
                        messages.WARNING
                    )
            else:
                self.message_user(
                    request,
                    f"{req.reference} - No violations",
                    messages.INFO
                )


# =============== Purchase Order Admin ===============

@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'reference', 'title', 'creator', 
                    'department', 'supplier', 'status_badge', 'total_amount', 
                    'created_at']
    list_filter = ['status', 'department', 'created_at']
    search_fields = ['order_number', 'reference', 'title', 
                     'creator__username', 'supplier__name']
    readonly_fields = ['order_number', 'reference', 'status', 'created_at', 
                       'updated_at', 'submitted_at', 'approved_at', 'rejected_at']
    inlines = [PurchaseOrderLineInline, OrderAttachmentInline]
    ordering = ['-created_at']
    
    fieldsets = (
        ('Informations Générales', {
            'fields': ('order_number', 'reference', 'title', 'description', 'notes')
        }),
        ('Relations', {
            'fields': ('creator', 'department', 'supplier', 
                       'purchase_request', 'workflow')
        }),
        ('Statut', {
            'fields': ('status', 'submitted_at', 'approved_at', 'rejected_at')
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['submit_for_approval_action', 'return_to_draft_action', 
               'show_violations_action']
    
    def status_badge(self, obj):
        colors = {
            'draft': 'gray',
            'in_approval': 'orange',
            'approved': 'green',
            'rejected': 'red',
        }
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 10px; border-radius: 3px;">{}</span>',
            colors.get(obj.status, 'gray'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def total_amount(self, obj):
        return f"{obj.get_total_amount():.2f}"
    total_amount.short_description = 'Total Amount'
    
    @admin.action(description='Submit selected orders for approval')
    def submit_for_approval_action(self, request, queryset):
        """Submit orders for approval using model method"""
        result = PurchaseOrder.submit_multiple_for_approval(queryset, request.user)
        
        if result['success']:
            self.message_user(
                request,
                f"{len(result['success'])} order(s) submitted for approval",
                messages.SUCCESS
            )
        
        for order, error in result['errors']:
            self.message_user(
                request,
                f"Error submitting {order.reference}: {error}",
                messages.ERROR
            )
    
    @admin.action(description='Return selected orders to draft')
    def return_to_draft_action(self, request, queryset):
        """Return orders to draft using model method"""
        result = PurchaseOrder.return_multiple_to_draft(queryset, request.user)
        
        if result['success']:
            self.message_user(
                request,
                f"{len(result['success'])} order(s) returned to draft",
                messages.SUCCESS
            )
        
        for order, error in result['errors']:
            self.message_user(
                request,
                f"Error returning {order.reference} to draft: {error}",
                messages.ERROR
            )
    
    @admin.action(description='Show category limit violations')
    def show_violations_action(self, request, queryset):
        """Show violations using model method"""
        report = PurchaseOrder.get_violations_report(queryset)
        
        for item in report:
            order = item['order']
            violations = item['violations']
            
            if violations:
                for cat_id, violation in violations.items():
                    self.message_user(
                        request,
                        f"{order.reference} - {violation['category'].name}: "
                        f"{violation['total_amount']:.2f} exceeds limit of "
                        f"{violation['limit']:.2f}",
                        messages.WARNING
                    )
            else:
                self.message_user(
                    request,
                    f"{order.reference} - No violations",
                    messages.INFO
                )


# =============== Delivery Confirmation Admin ===============

@admin.register(DeliveryConfirmation)
class DeliveryConfirmationAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'line', 'received_quantity', 
                    'received_date', 'confirmed_by', 'created_at']
    list_filter = ['received_date', 'created_at']
    search_fields = ['order__order_number', 'order__reference', 
                     'line__product_description', 'confirmed_by__username']
    readonly_fields = ['confirmed_by', 'created_at', 'updated_at']
    ordering = ['-received_date', '-created_at']
    
    fieldsets = (
        ('Informations Générales', {
            'fields': ('order', 'line', 'received_quantity', 'received_date')
        }),
        ('Métadonnées', {
            'fields': ('confirmed_by', 'created_at', 'updated_at')
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        if not change:  # Only set on creation
            obj.confirmed_by = request.user
        super().save_model(request, obj, form, change)


# =============== Delivery Note Admin ===============

@admin.register(DeliveryNote)
class DeliveryNoteAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'note_number', 'delivery_date', 
                    'created_by', 'created_at']
    list_filter = ['delivery_date', 'created_at']
    search_fields = ['order__order_number', 'order__reference', 
                     'note_number', 'created_by__username']
    readonly_fields = ['created_by', 'created_at', 'updated_at']
    ordering = ['-delivery_date', '-created_at']
    
    fieldsets = (
        ('Informations Générales', {
            'fields': ('order', 'note_number', 'delivery_date')
        }),
        ('Métadonnées', {
            'fields': ('created_by', 'created_at', 'updated_at')
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        if not change:  # Only set on creation
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
