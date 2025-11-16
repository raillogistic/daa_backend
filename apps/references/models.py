from django.db import models
from django.utils.translation import gettext_lazy as _


class SecteurActivite(models.Model):
    """Business sector/activity sector"""
    name = models.CharField(
        max_length=200,
        unique=True,
        verbose_name=_("Nom du secteur"),
        help_text=_("Nom du secteur d'activité")
    )
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Description"),
        help_text=_("Description du secteur d'activité")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def desc(self):
        """Return name for use in reference selects"""
        return self.name

    class Meta:
        verbose_name = _("Secteur d'activité")
        verbose_name_plural = _("Secteurs d'activité")
        ordering = ['name']

    def __str__(self):
        return self.name


class Supplier(models.Model):
    """Supplier/Vendor information"""
    name = models.CharField(max_length=200, verbose_name=_("Nom du fournisseur"))
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    active = models.BooleanField(default=True, verbose_name=_("Actif"))
    nif=models.CharField(max_length=50, blank=True, null=True, verbose_name=_("NIF"))
    art=models.CharField(max_length=50, blank=True, null=True, verbose_name=_("ART"))
    nis=models.CharField(max_length=50, blank=True, null=True, verbose_name=_("NIS"))
    rc=models.CharField(max_length=50, blank=True, null=True, verbose_name=_("RC"))
    secteur_activite = models.ManyToManyField(
        'SecteurActivite',
        blank=True,
        verbose_name=_("Secteurs d'activité"),
        help_text=_("Secteurs d'activité du fournisseur"),
        related_name='suppliers'
    )
    website = models.URLField(blank=True, null=True, verbose_name=_("Site web"))
    notes = models.TextField(
        blank=True, 
        null=True,
        verbose_name=_("Notes"),
        help_text=_("Notes supplémentaires sur le fournisseur")
    )
    
    @property
    def desc(self):
        """Return name for use in reference selects"""
        return self.name
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Fournisseur")
        verbose_name_plural = _("Fournisseurs")
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_total_spending(self, category=None):
        """Calculate total spending with this supplier (HT - excluding tax)"""
        from apps.purchase.models import PurchaseOrder
        
        orders = PurchaseOrder.objects.filter(
            supplier=self,
            status='approved'
        )
        
        if category:
            # Calculate category total HT (before tax, after line discounts)
            total = 0
            for order in orders:
                # Sum line totals before TVA for this category
                for line in order.lines.filter(category=category):
                    total += float(line.get_line_total_before_tva())
            return total
        
        # Use total before TVA (HT) instead of total amount (TTC)
        return sum(float(order.get_total_before_tva()) for order in orders)

    def get_spending_by_category(self):
        """Get spending breakdown by category (HT - excluding tax)"""
        from apps.purchase.models import PurchaseOrderLine
        
        spending = {}
        lines = PurchaseOrderLine.objects.filter(
            order__supplier=self,
            order__status='approved'
        ).select_related('category')
        
        for line in lines:
            category_name = line.category.name if line.category else 'Unknown'
            if category_name not in spending:
                spending[category_name] = 0
            # Use line total before TVA (accounts for line-level discounts)
            spending[category_name] += float(line.get_line_total_before_tva())
        
        return spending

    def get_history_with_spending_by_category_per_year(self):
        """Get supplier history with spending breakdown by category per year (HT - excluding tax)"""
        from apps.purchase.models import PurchaseOrder, PurchaseOrderLine
        from django.utils import timezone
        
        # Get all approved purchase orders for this supplier
        orders = PurchaseOrder.objects.filter(
            supplier=self,
            status='approved'
        ).order_by('-approved_at', '-created_at')
        
        # Get spending by category per year
        spending_by_year_category = {}
        
        # Get all order lines with their order's approved date
        lines = PurchaseOrderLine.objects.filter(
            order__supplier=self,
            order__status='approved'
        ).select_related('order', 'category')
        
        for line in lines:
            # Get year from approved_at or created_at
            order = line.order
            if order.approved_at:
                year = order.approved_at.year
            elif order.created_at:
                year = order.created_at.year
            else:
                year = timezone.now().year
            
            category_name = line.category.name if line.category else 'Unknown'
            
            if year not in spending_by_year_category:
                spending_by_year_category[year] = {}
            
            if category_name not in spending_by_year_category[year]:
                spending_by_year_category[year][category_name] = 0
            
            # Use line total before TVA (HT) instead of subtotal
            # This accounts for line-level discounts
            spending_by_year_category[year][category_name] += float(line.get_line_total_before_tva())
        
        # Format order history
        order_history = []
        for order in orders:
            order_history.append({
                'id': order.id,
                'reference': order.reference or order.order_number or f'PO-{order.id}',
                'order_number': order.order_number,
                'title': order.title,
                'status': order.status,
                # Use total before TVA (HT) instead of total amount (TTC)
                'total_amount': float(order.get_total_before_tva()),
                'approved_at': order.approved_at.isoformat() if order.approved_at else None,
                'created_at': order.created_at.isoformat(),
                'department': order.department.shortcut if order.department and order.department.shortcut else (order.department.name if order.department else None),
            })
        
        return {
            'supplier': {
                'id': self.id,
                'name': self.name,
                'email': self.email,
                'phone': self.phone,
                'address': self.address,
                'nif': self.nif,
                'art': self.art,
                'nis': self.nis,
                'rc': self.rc,
                'secteur_activite': [{'id': s.id, 'name': s.name} for s in self.secteur_activite.all()],
            },
            'order_history': order_history,
            'spending_by_year_category': spending_by_year_category,
            'total_spending': float(self.get_total_spending()),
        }


class SupplierContact(models.Model):
    """Contact person for suppliers"""
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        related_name='contacts',
        verbose_name=_("Fournisseur")
    )
    name = models.CharField(
        max_length=200,
        verbose_name=_("Nom"),
        help_text=_("Nom complet de la personne de contact")
    )
    phone = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name=_("Téléphone"),
        help_text=_("Numéro de téléphone")
    )
    email = models.EmailField(
        blank=True,
        null=True,
        verbose_name=_("Email"),
        help_text=_("Adresse email")
    )
    position = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name=_("Poste"),
        help_text=_("Poste ou fonction de la personne")
    )
    is_primary = models.BooleanField(
        default=False,
        verbose_name=_("Contact principal"),
        help_text=_("Indique si c'est le contact principal")
    )
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Notes"),
        help_text=_("Notes supplémentaires sur ce contact")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Contact fournisseur")
        verbose_name_plural = _("Contacts fournisseur")
        ordering = ['-is_primary', 'name']

    def __str__(self):
        return f"{self.name} - {self.supplier.name}"


class SupplierAttachment(models.Model):
    """Document attachments for suppliers"""
    supplier = models.ForeignKey(
        Supplier, 
        on_delete=models.CASCADE, 
        related_name='attachments',
        verbose_name=_("Fournisseur")
    )
    title = models.CharField(
        max_length=255,
        verbose_name=_("Titre"),
        help_text=_("Titre ou description du document")
    )
    file = models.FileField(
        upload_to='suppliers/%Y/%m/', 
        verbose_name=_("Fichier")
    )
    filename = models.CharField(max_length=255)
    uploaded_by = models.ForeignKey(
        'authentication.CustomUser', 
        on_delete=models.PROTECT,
        verbose_name=_("Téléchargé par")
    )
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Date de téléchargement"))
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))

    class Meta:
        verbose_name = _("Pièce jointe fournisseur")
        verbose_name_plural = _("Pièces jointes fournisseur")
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.supplier.name} - {self.title}"

    def save(self, *args, **kwargs):
        if not self.filename:
            self.filename = self.file.name
        super().save(*args, **kwargs)


class DynamicStatus(models.Model):
    """Dynamic status for purchase requests - dynamically managed"""
    name = models.CharField(max_length=100, unique=True, verbose_name=_("Nom du statut"))
    color = models.CharField(
        max_length=50,
        default='#1890ff',
        verbose_name=_("Couleur"),
        help_text=_("Couleur pour l'affichage (format hexadécimal, ex: #1890ff)")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    @property
    def desc(self):
        """Return name for use in reference selects"""
        return self.name
    
    class Meta:
        verbose_name = _("Statut dynamique")
        verbose_name_plural = _("Statuts dynamiques")
        ordering = ['name']
    
    def __str__(self):
        return self.name