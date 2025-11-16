from django.contrib import admin
from .models import Department, CompanySettings


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'shortcut', 'code', 'manager', 'active', 'created_at']
    list_filter = ['active', 'created_at']
    search_fields = ['name', 'code', 'shortcut']
    ordering = ['name']


@admin.register(CompanySettings)
class CompanySettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Basic Information', {
            'fields': ('company_name', 'secondary_name', 'logo')
        }),
        ('Contact Information', {
            'fields': ('phone','fax', 'email', 'website', 'address')
        }),
        ('Bank Details', {
            'fields': ('bank_name', 'bank_account', 'rib')
        }),
        ('Registration Details', {
            'fields': ('rc', 'nif', 'ai', 'nis', 'capital')
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at')
    
    def has_add_permission(self, request):
        # Prevent adding more than one instance
        return not CompanySettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        # Prevent deletion of the only instance
        return False