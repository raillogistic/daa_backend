# Generated migration to add amount_limit field to WorkflowStep

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('workflow', '0005_add_interim_model'),
    ]

    operations = [
        migrations.AddField(
            model_name='workflowstep',
            name='amount_limit',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text="Montant minimum du bon de commande pour que cette étape soit requise. Laissez vide pour que l'étape soit toujours requise.",
                max_digits=15,
                null=True,
                verbose_name='Montant minimum (DA)'
            ),
        ),
    ]

