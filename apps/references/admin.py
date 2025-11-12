from django.contrib import admin
from django.utils.html import format_html
from .models import Supplier, DynamicStatus


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name','email', 'phone', 'active']
    list_filter = ['active', 'created_at']
    search_fields = ['name', 'email']
    ordering = ['name']


@admin.register(DynamicStatus)
class DynamicStatusAdmin(admin.ModelAdmin):
    list_display = ['name', 'color_display', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'color']
    ordering = ['name']
    
    def color_display(self, obj):
        if obj.color:
            return format_html(
                '<span style="display: inline-block; width: 20px; height: 20px; '
                'background-color: {}; border: 1px solid rgba(0,0,0,0.1); border-radius: 4px; '
                'vertical-align: middle; margin-right: 8px;"></span>{}',
                obj.color, obj.color
            )
        return '-'
    color_display.short_description = 'Couleur'
