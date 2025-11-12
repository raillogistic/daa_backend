# Generated manually
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('references', '0003_rename_securitystatus_to_dynamicstatus_and_remove_fields'),
    ]

    operations = [
        migrations.AddField(
            model_name='dynamicstatus',
            name='color',
            field=models.CharField(
                default='#1890ff',
                help_text="Couleur pour l'affichage (format hexadécimal, ex: #1890ff)",
                max_length=50,
                verbose_name='Couleur'
            ),
        ),
    ]

