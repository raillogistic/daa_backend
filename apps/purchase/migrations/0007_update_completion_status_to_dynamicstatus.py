# Generated manually
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('references', '0003_rename_securitystatus_to_dynamicstatus_and_remove_fields'),
        ('purchase', '0006_purchaserequest_completion_status'),
    ]

    operations = [
        # Update foreign key to point to DynamicStatus
        migrations.AlterField(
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

