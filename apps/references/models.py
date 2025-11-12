from django.db import models
from django.utils.translation import gettext_lazy as _


class Supplier(models.Model):
    """Supplier/Vendor information"""
    name = models.CharField(max_length=200, verbose_name=_("Nom du fournisseur"))
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    active = models.BooleanField(default=True, verbose_name=_("Actif"))
    nif=models.CharField(max_length=50, blank=True, null=True)
    art=models.CharField(max_length=50, blank=True, null=True)
    nis=models.CharField(max_length=50, blank=True, null=True)
    rc=models.CharField(max_length=50, blank=True, null=True)
    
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
                'department': order.department.name if order.department else None,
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
            },
            'order_history': order_history,
            'spending_by_year_category': spending_by_year_category,
            'total_spending': float(self.get_total_spending()),
        }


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