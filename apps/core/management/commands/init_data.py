from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction
from decimal import Decimal
from apps.core.models import Department
from apps.references.models import Supplier
from apps.products.models import ProductCategory

User = get_user_model()


class Command(BaseCommand):
    help = 'Initialize departments, users, suppliers, and product categories'

    def add_arguments(self, parser):
        parser.add_argument(
            '--skip-existing',
            action='store_true',
            help='Skip creation if department/user/supplier already exists',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        skip_existing = options.get('skip_existing', False)
        
        # Password for all users
        password = 's1813830'
        
        # Department 1: DIRECTION DES SYSTEMES D'INFORMATION ET NUMERISATION (DSIN)
        dept_dsin_name = "DIRECTION DES SYSTEMES D'INFORMATION ET NUMERISATION"
        dept_dsin_shortcut = "DSIN"
        
        # Department 2: DIRECTION DES ACHATS ET APPROVISIONNEMENT (DAA)
        dept_daa_name = "DIRECTION DES ACHATS ET APPROVISIONNEMENT"
        dept_daa_shortcut = "DAA"
        
        # Department 3: DIRECTION FINANCES ET COMPTABILITE (DFC)
        dept_dfc_name = "DIRECTION FINANCES ET COMPTABILITE"
        dept_dfc_shortcut = "DFC"
        
        # Create departments
        self.stdout.write(self.style.SUCCESS('\n=== Creating Departments ==='))
        
        # DSIN Department
        dept_dsin, created = Department.objects.get_or_create(
            name=dept_dsin_name,
            defaults={'shortcut': dept_dsin_shortcut, 'active': True}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Created department: {dept_dsin_name}'))
        elif skip_existing:
            self.stdout.write(self.style.WARNING(f'⊘ Skipped department (exists): {dept_dsin_name}'))
        else:
            self.stdout.write(self.style.WARNING(f'⊘ Department already exists: {dept_dsin_name}'))
        
        # DAA Department
        dept_daa, created = Department.objects.get_or_create(
            name=dept_daa_name,
            defaults={'shortcut': dept_daa_shortcut, 'active': True}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Created department: {dept_daa_name}'))
        elif skip_existing:
            self.stdout.write(self.style.WARNING(f'⊘ Skipped department (exists): {dept_daa_name}'))
        else:
            self.stdout.write(self.style.WARNING(f'⊘ Department already exists: {dept_daa_name}'))
        
        # DFC Department
        dept_dfc, created = Department.objects.get_or_create(
            name=dept_dfc_name,
            defaults={'shortcut': dept_dfc_shortcut, 'active': True}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Created department: {dept_dfc_name}'))
        elif skip_existing:
            self.stdout.write(self.style.WARNING(f'⊘ Skipped department (exists): {dept_dfc_name}'))
        else:
            self.stdout.write(self.style.WARNING(f'⊘ Department already exists: {dept_dfc_name}'))
        
        # Create users
        self.stdout.write(self.style.SUCCESS('\n=== Creating Users ==='))
        
        # DSIN Manager: k.milia (MILIA KHALED)
        user_k_milia, created = User.objects.get_or_create(
            username='k.milia',
            defaults={
                'first_name': 'KHALED',
                'last_name': 'MILIA',
                'email': 'k.milia@example.com',
                'is_active': True,
                'department': dept_dsin,
            }
        )
        if created:
            user_k_milia.set_password(password)
            user_k_milia.save()
            self.stdout.write(self.style.SUCCESS(f'✓ Created user: k.milia (MILIA KHALED)'))
        else:
            if not skip_existing:
                # Update existing user
                user_k_milia.set_password(password)
                user_k_milia.first_name = 'KHALED'
                user_k_milia.last_name = 'MILIA'
                user_k_milia.email = 'k.milia@example.com'
                user_k_milia.department = dept_dsin
                user_k_milia.save()
                self.stdout.write(self.style.WARNING(f'⊘ Updated user: k.milia (MILIA KHALED)'))
            else:
                self.stdout.write(self.style.WARNING(f'⊘ Skipped user (exists): k.milia'))
        
        # DSIN User: s.rouini (ROUINI SEYFALLAH) - Superuser
        user_s_rouini, created = User.objects.get_or_create(
            username='s.rouini',
            defaults={
                'first_name': 'SEYFALLAH',
                'last_name': 'ROUINI',
                'email': 's.rouini@example.com',
                'is_active': True,
                'is_superuser': True,
                'is_staff': True,
                'department': dept_dsin,
            }
        )
        if created:
            user_s_rouini.set_password(password)
            user_s_rouini.save()
            self.stdout.write(self.style.SUCCESS(f'✓ Created user: s.rouini (ROUINI SEYFALLAH) as superuser'))
        else:
            if not skip_existing:
                user_s_rouini.set_password(password)
                user_s_rouini.first_name = 'SEYFALLAH'
                user_s_rouini.last_name = 'ROUINI'
                user_s_rouini.email = 's.rouini@example.com'
                user_s_rouini.department = dept_dsin
                user_s_rouini.is_superuser = True
                user_s_rouini.is_staff = True
                user_s_rouini.save()
                self.stdout.write(self.style.WARNING(f'⊘ Updated user: s.rouini (ROUINI SEYFALLAH) as superuser'))
            else:
                self.stdout.write(self.style.WARNING(f'⊘ Skipped user (exists): s.rouini'))
        
        # DAA Manager: h.farhi (HAMID FARHI)
        user_h_farhi, created = User.objects.get_or_create(
            username='h.farhi',
            defaults={
                'first_name': 'HAMID',
                'last_name': 'FARHI',
                'email': 'h.farhi@example.com',
                'is_active': True,
                'department': dept_daa,
                'is_direction_des_achat': True,  # DAA manager should have this flag
            }
        )
        if created:
            user_h_farhi.set_password(password)
            user_h_farhi.save()
            self.stdout.write(self.style.SUCCESS(f'✓ Created user: h.farhi (HAMID FARHI)'))
        else:
            if not skip_existing:
                user_h_farhi.set_password(password)
                user_h_farhi.first_name = 'HAMID'
                user_h_farhi.last_name = 'FARHI'
                user_h_farhi.email = 'h.farhi@example.com'
                user_h_farhi.department = dept_daa
                user_h_farhi.is_direction_des_achat = True
                user_h_farhi.save()
                self.stdout.write(self.style.WARNING(f'⊘ Updated user: h.farhi (HAMID FARHI)'))
            else:
                self.stdout.write(self.style.WARNING(f'⊘ Skipped user (exists): h.farhi'))
        
        # DAA User: b.deramchia - with is_direction_des_achat flag
        user_b_deramchia, created = User.objects.get_or_create(
            username='b.deramchia',
            defaults={
                'first_name': '',
                'last_name': 'DERAMCHIA',
                'email': 'b.deramchia@example.com',
                'is_active': True,
                'department': dept_daa,
                'is_direction_des_achat': True,
            }
        )
        if created:
            user_b_deramchia.set_password(password)
            user_b_deramchia.save()
            self.stdout.write(self.style.SUCCESS(f'✓ Created user: b.deramchia (with is_direction_des_achat flag)'))
        else:
            if not skip_existing:
                user_b_deramchia.set_password(password)
                user_b_deramchia.last_name = 'DERAMCHIA'
                user_b_deramchia.email = 'b.deramchia@example.com'
                user_b_deramchia.department = dept_daa
                user_b_deramchia.is_direction_des_achat = True
                user_b_deramchia.save()
                self.stdout.write(self.style.WARNING(f'⊘ Updated user: b.deramchia (with is_direction_des_achat flag)'))
            else:
                self.stdout.write(self.style.WARNING(f'⊘ Skipped user (exists): b.deramchia'))
        
        # DFC Manager: m.bouala (MOURAD BOUALA)
        user_m_bouala, created = User.objects.get_or_create(
            username='m.bouala',
            defaults={
                'first_name': 'MOURAD',
                'last_name': 'BOUALA',
                'email': 'm.bouala@example.com',
                'is_active': True,
                'department': dept_dfc,
            }
        )
        if created:
            user_m_bouala.set_password(password)
            user_m_bouala.save()
            self.stdout.write(self.style.SUCCESS(f'✓ Created user: m.bouala (MOURAD BOUALA)'))
        else:
            if not skip_existing:
                user_m_bouala.set_password(password)
                user_m_bouala.first_name = 'MOURAD'
                user_m_bouala.last_name = 'BOUALA'
                user_m_bouala.email = 'm.bouala@example.com'
                user_m_bouala.department = dept_dfc
                user_m_bouala.save()
                self.stdout.write(self.style.WARNING(f'⊘ Updated user: m.bouala (MOURAD BOUALA)'))
            else:
                self.stdout.write(self.style.WARNING(f'⊘ Skipped user (exists): m.bouala'))
        
        # Assign managers to departments
        self.stdout.write(self.style.SUCCESS('\n=== Assigning Managers to Departments ==='))
        
        dept_dsin.manager = user_k_milia
        dept_dsin.save()
        self.stdout.write(self.style.SUCCESS(f'✓ Assigned {user_k_milia.username} as manager of {dept_dsin_name}'))
        
        dept_daa.manager = user_h_farhi
        dept_daa.save()
        self.stdout.write(self.style.SUCCESS(f'✓ Assigned {user_h_farhi.username} as manager of {dept_daa_name}'))
        
        dept_dfc.manager = user_m_bouala
        dept_dfc.save()
        self.stdout.write(self.style.SUCCESS(f'✓ Assigned {user_m_bouala.username} as manager of {dept_dfc_name}'))
        
        # Create suppliers
        self.stdout.write(self.style.SUCCESS('\n=== Creating Suppliers ==='))
        
        suppliers = [
            'ADVANCED OFFICE',
            'GS.COMPUTER',
            'MARTOFFFICE',  # Note: Using exact spelling as specified
            'MEI INFORMATIQUE',
        ]
        
        for supplier_name in suppliers:
            supplier, created = Supplier.objects.get_or_create(
                name=supplier_name,
                defaults={'active': True}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ Created supplier: {supplier_name}'))
            elif skip_existing:
                self.stdout.write(self.style.WARNING(f'⊘ Skipped supplier (exists): {supplier_name}'))
            else:
                self.stdout.write(self.style.WARNING(f'⊘ Supplier already exists: {supplier_name}'))
        
        # Create product categories
        self.stdout.write(self.style.SUCCESS('\n=== Creating Product Categories ==='))
        
        categories = [
            {
                'name': 'Fournitures (Consommables, Équipements, Matériels, etc.)',
                'spending_limit': Decimal('8000000.00'),
            },
            {
                'name': 'Travaux (Construction, Installation, G.O., Rénovation)',
                'spending_limit': Decimal('8000000.00'),
            },
            {
                'name': 'Études et Services',
                'spending_limit': Decimal('4000000.00'),
            },
        ]
        
        for category_data in categories:
            category, created = ProductCategory.objects.get_or_create(
                name=category_data['name'],
                defaults={
                    'spending_limit': category_data['spending_limit'],
                    'active': True,
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(
                    f'✓ Created category: {category_data["name"]} '
                    f'(spending limit: {category_data["spending_limit"]:,})'
                ))
            elif skip_existing:
                self.stdout.write(self.style.WARNING(f'⊘ Skipped category (exists): {category_data["name"]}'))
            else:
                # Update spending limit if it differs
                if category.spending_limit != category_data['spending_limit']:
                    category.spending_limit = category_data['spending_limit']
                    category.save()
                    self.stdout.write(self.style.WARNING(
                        f'⊘ Updated category: {category_data["name"]} '
                        f'(spending limit: {category_data["spending_limit"]:,})'
                    ))
                else:
                    self.stdout.write(self.style.WARNING(f'⊘ Category already exists: {category_data["name"]}'))
        
        self.stdout.write(self.style.SUCCESS('\n=== Summary ==='))
        self.stdout.write(self.style.SUCCESS('✓ All departments, users, suppliers, and product categories have been created/updated!'))
        self.stdout.write(self.style.SUCCESS(f'\nPassword for all users: {password}'))

