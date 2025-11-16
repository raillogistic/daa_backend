from django.contrib import admin
from django.utils.html import format_html
from .models import Supplier, DynamicStatus, SecteurActivite, SupplierContact


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name','email', 'phone', 'active', 'secteurs_display', 'contacts_count']
    list_filter = ['active', 'secteur_activite', 'created_at']
    search_fields = ['name', 'email']
    ordering = ['name']
    filter_horizontal = ['secteur_activite']
    
    def secteurs_display(self, obj):
        """Affiche les secteurs d'activité du fournisseur"""
        secteurs = obj.secteur_activite.all()
        if secteurs:
            return ', '.join([s.name for s in secteurs])
        return '-'
    secteurs_display.short_description = 'Secteurs d\'activité'
    
    def contacts_count(self, obj):
        """Affiche le nombre de contacts"""
        count = obj.contacts.count()
        if count > 0:
            return format_html(
                '<a href="/admin/references/suppliercontact/?supplier__id__exact={}">{}</a>',
                obj.id, count
            )
        return '0'
    contacts_count.short_description = 'Contacts'


@admin.register(SupplierContact)
class SupplierContactAdmin(admin.ModelAdmin):
    list_display = ['name', 'supplier', 'position', 'phone', 'email', 'is_primary', 'created_at']
    list_filter = ['is_primary', 'created_at', 'supplier']
    search_fields = ['name', 'email', 'phone', 'position', 'supplier__name']
    ordering = ['-is_primary', 'name']
    list_editable = ['is_primary']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Informations principales', {
            'fields': ('supplier', 'name', 'position', 'is_primary')
        }),
        ('Coordonnées', {
            'fields': ('phone', 'email')
        }),
        ('Autres', {
            'fields': ('notes', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(SecteurActivite)
class SecteurActiviteAdmin(admin.ModelAdmin):
    list_display = ['name', 'suppliers_count', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'description']
    ordering = ['name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Informations principales', {
            'fields': ('name', 'description')
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def suppliers_count(self, obj):
        """Affiche le nombre de fournisseurs associés"""
        count = obj.suppliers.count()
        if count > 0:
            return format_html(
                '<a href="/admin/references/supplier/?secteur_activite__id__exact={}">{}</a>',
                obj.id, count
            )
        return '0'
    suppliers_count.short_description = 'Nombre de fournisseurs'
    suppliers_count.admin_order_field = 'suppliers__count'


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
