# Generated manually
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('references', '0003_rename_securitystatus_to_dynamicstatus_and_remove_fields'),
        ('purchase', '0006_purchaserequest_completion_status'),
    ]

    operations = [
        # This migration is now redundant since 0006 already references DynamicStatus
        # But we keep it for migration history consistency
        # No operation needed - field already points to DynamicStatus
    ]

