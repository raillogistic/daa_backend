# Generated manually
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('references', '0002_securitystatus'),
        ('purchase', '0005_remove_purchaseorder_purchase_request_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='purchaserequest',
            name='completion_status',
            field=models.ForeignKey(
                blank=True,
                help_text="Statut de complétion de sécurité (uniquement pour les demandes validées)",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='purchase_requests',
                to='references.securitystatus',
                verbose_name='Statut de complétion'
            ),
        ),
    ]

