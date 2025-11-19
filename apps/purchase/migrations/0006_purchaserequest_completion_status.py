# Generated manually
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        # Depend on the migration that creates DynamicStatus (after SecurityStatus was renamed)
        ('references', '0003_rename_securitystatus_to_dynamicstatus_and_remove_fields'),
        ('purchase', '0005_remove_purchaseorder_purchase_request_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='purchaserequest',
            name='completion_status',
            field=models.ForeignKey(
                blank=True,
                help_text="Statut de complétion dynamique (uniquement pour les demandes validées)",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='purchase_requests',
                to='references.dynamicstatus',
                verbose_name='Statut de complétion'
            ),
        ),
    ]

