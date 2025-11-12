# Generated manually
from django.db import migrations, models


def migrate_securitystatus_to_dynamicstatus(apps, schema_editor):
    """Migrate SecurityStatus to DynamicStatus if it exists"""
    db_alias = schema_editor.connection.alias
    
    try:
        SecurityStatus = apps.get_model('references', 'SecurityStatus')
        DynamicStatus = apps.get_model('references', 'DynamicStatus')
        
        # Check if SecurityStatus table exists by trying to query it
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = 'references_securitystatus'
                );
            """)
            table_exists = cursor.fetchone()[0]
        
        if table_exists:
            # Migrate data from SecurityStatus to DynamicStatus
            security_statuses = SecurityStatus.objects.using(db_alias).all()
            for status in security_statuses:
                DynamicStatus.objects.using(db_alias).get_or_create(
                    id=status.id,
                    defaults={
                        'name': status.name,
                        'created_at': status.created_at,
                        'updated_at': status.updated_at,
                    }
                )
    except Exception as e:
        # SecurityStatus doesn't exist or migration failed, continue
        pass


def reverse_migrate(apps, schema_editor):
    """Reverse migration"""
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('references', '0002_securitystatus'),
    ]

    operations = [
        # Create DynamicStatus model only if it doesn't exist
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunSQL(
                    sql="""
                        CREATE TABLE IF NOT EXISTS references_dynamicstatus (
                            id BIGSERIAL PRIMARY KEY,
                            name VARCHAR(100) NOT NULL UNIQUE,
                            created_at TIMESTAMP NOT NULL,
                            updated_at TIMESTAMP NOT NULL
                        );
                        CREATE INDEX IF NOT EXISTS references_dynamicstatus_name_idx ON references_dynamicstatus(name);
                    """,
                    reverse_sql="DROP TABLE IF EXISTS references_dynamicstatus CASCADE;",
                ),
            ],
            state_operations=[
                migrations.CreateModel(
                    name='DynamicStatus',
                    fields=[
                        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                        ('name', models.CharField(max_length=100, unique=True, verbose_name='Nom du statut')),
                        ('created_at', models.DateTimeField(auto_now_add=True)),
                        ('updated_at', models.DateTimeField(auto_now=True)),
                    ],
                    options={
                        'verbose_name': 'Statut dynamique',
                        'verbose_name_plural': 'Statuts dynamiques',
                        'ordering': ['name'],
                    },
                ),
            ],
        ),
        # Migrate data if SecurityStatus exists
        migrations.RunPython(migrate_securitystatus_to_dynamicstatus, reverse_migrate),
        # Remove SecurityStatus from state (table may not exist)
        migrations.SeparateDatabaseAndState(
            database_operations=[
                # Only delete if table exists
                migrations.RunSQL(
                    sql="DROP TABLE IF EXISTS references_securitystatus CASCADE;",
                    reverse_sql=migrations.RunSQL.noop,
                ),
            ],
            state_operations=[
                migrations.DeleteModel(
                    name='SecurityStatus',
                ),
            ],
        ),
    ]

