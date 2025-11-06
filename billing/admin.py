from django.contrib import admin
from django.apps import apps
from .models import Facture

class FactureAdmin(admin.ModelAdmin):
    """
    Custom admin configuration for the Facture model.
    """
    def delete_queryset(self, request, queryset):
        """
        Overrides the default behavior to ensure that the custom delete() method
        on the Facture model is called for each object during bulk deletion.
        """
        for obj in queryset:
            obj.delete()

# Explicitly register the Facture model with its custom admin class.
admin.site.register(Facture, FactureAdmin)

# Auto-register all other models from the 'billing' app that don't have a custom admin.
app = apps.get_app_config('billing')
for model in app.get_models():
    # The 'if' condition prevents a 'NotRegistered' error if the model is already registered.
    if model not in admin.site._registry:
        admin.site.register(model)


