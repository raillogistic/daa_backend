from django.contrib import admin
from .models import Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name','email', 'phone', 'active']
    list_filter = ['active', 'created_at']
    search_fields = ['name', 'email']
    ordering = ['name']
