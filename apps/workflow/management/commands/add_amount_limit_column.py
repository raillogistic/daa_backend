"""
Django management command to add amount_limit column to workflow_workflowstep table
Run: python manage.py add_amount_limit_column
"""
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = 'Add amount_limit column to workflow_workflowstep table'

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            try:
                # Check if column already exists
                cursor.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name='workflow_workflowstep' 
                    AND column_name='amount_limit'
                """)
                
                if cursor.fetchone():
                    self.stdout.write(
                        self.style.WARNING('Column amount_limit already exists. Skipping.')
                    )
                    return
                
                # Add the column
                cursor.execute("""
                    ALTER TABLE workflow_workflowstep 
                    ADD COLUMN amount_limit NUMERIC(15, 2) NULL
                """)
                
                # Add comment
                cursor.execute("""
                    COMMENT ON COLUMN workflow_workflowstep.amount_limit IS 
                    'Montant minimum du bon de commande pour que cette étape soit requise. Laissez vide pour que l''étape soit toujours requise.'
                """)
                
                self.stdout.write(
                    self.style.SUCCESS('Successfully added amount_limit column to workflow_workflowstep table')
                )
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Error adding column: {str(e)}')
                )
                raise

