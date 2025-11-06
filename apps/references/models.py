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
        """Calculate total spending with this supplier"""
        from apps.purchase.models import PurchaseOrder
        
        orders = PurchaseOrder.objects.filter(
            supplier=self,
            status='approved'
        )
        
        if category:
            total = 0
            for order in orders:
                total += order.get_category_total(category)
            return total
        
        return sum(order.get_total_amount() for order in orders)

    def get_spending_by_category(self):
        """Get spending breakdown by category"""
        from apps.purchase.models import PurchaseOrderLine
        from django.db.models import Sum
        
        spending = {}
        lines = PurchaseOrderLine.objects.filter(
            order__supplier=self,
            order__status='approved'
        ).values('category__name').annotate(total=Sum('subtotal'))
        
        for line in lines:
            spending[line['category__name']] = line['total']
        
        return spending
