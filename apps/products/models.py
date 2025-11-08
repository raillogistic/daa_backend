from django.db import models
from django.utils.translation import gettext_lazy as _


class DocumentType(models.Model):
    """Required document types for validation"""
    name = models.CharField(max_length=200, verbose_name=_("Type de document"))
    code = models.CharField(max_length=50, unique=True,null=True, blank=True)
    description = models.TextField(blank=True, null=True)
    active = models.BooleanField(default=True, verbose_name=_("Actif"))

    class Meta:
        app_label = 'products'
        verbose_name = _("Type de document")
        verbose_name_plural = _("Types de documents")
        ordering = ['name']

    def __str__(self):
        return self.name

class ProductCategory(models.Model):
    """Product categories with spending limits"""
    name = models.CharField(max_length=200, verbose_name=_("Catégorie"))
    reference = models.CharField(max_length=50, unique=True, null=True, blank=True, verbose_name=_("Référence"))
    spending_limit = models.DecimalField(
        max_digits=15, 
            decimal_places=2, 
        default=0,
        verbose_name=_("Limite de dépense")
    )
    warning_message = models.TextField(
        blank=True, 
        null=True,
        verbose_name=_("Message d'avertissement")
    )
    required_documents = models.ManyToManyField(
        DocumentType,
        through='CategoryDocument',
        related_name='categories',
        blank=True
    )
    active = models.BooleanField(default=True, verbose_name=_("Actif"))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'products'
        verbose_name = _("Catégorie de produit")
        verbose_name_plural = _("Catégories de produits")
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_required_documents(self):
        """Get list of required documents for this category"""
        return self.categorydocument_set.filter(required=True)

    def calculate_spending_with_supplier(self, supplier, exclude_request=None, exclude_order=None):
        """Calculate historical spending for this category with specific supplier in the current year"""
        from django.db.models import Sum
        from django.utils import timezone
        from apps.purchase.models import PurchaseOrderLine
        
        # Get current year start and end dates
        now = timezone.now()
        year_start = timezone.datetime(now.year, 1, 1, tzinfo=timezone.get_current_timezone())
        year_end = timezone.datetime(now.year, 12, 31, 23, 59, 59, 999999, tzinfo=timezone.get_current_timezone())
        
        # Sum from approved Purchase Orders with this supplier in the current year
        # Note: PurchaseRequests don't have suppliers, so they're not included
        # in supplier-specific spending calculations
        po_lines = PurchaseOrderLine.objects.filter(
            category=self,
            order__supplier=supplier,
            order__status='approved',
            order__approved_at__isnull=False,
            order__approved_at__gte=year_start,
            order__approved_at__lte=year_end
        )
        
        if exclude_order:
            po_lines = po_lines.exclude(order=exclude_order)
            
        po_total = po_lines.aggregate(total=Sum('subtotal'))['total'] or 0

        return po_total

    def check_limit_exceeded(self, supplier, current_amount, exclude_request=None, exclude_order=None):
        """Check if spending limit is exceeded"""
        historical = self.calculate_spending_with_supplier(
            supplier, 
            exclude_request=exclude_request,
            exclude_order=exclude_order
        )
        total = historical + current_amount
        
        return {
            'exceeded': total > self.spending_limit,
            'current_amount': current_amount,
            'historical_amount': historical,
            'total_amount': total,
            'limit': self.spending_limit,
            'warning_message': self.warning_message,
        }

class CategoryDocument(models.Model):
    """Link between categories and required documents"""
    category = models.ForeignKey(ProductCategory, on_delete=models.CASCADE)
    document_type = models.ForeignKey(DocumentType, on_delete=models.CASCADE)
    required = models.BooleanField(default=True, verbose_name=_("Obligatoire"))
    order = models.IntegerField(default=0, verbose_name=_("Ordre"))

    class Meta:
        app_label = 'products'
        verbose_name = _("Document requis")
        verbose_name_plural = _("Documents requis")
        ordering = ['order', 'document_type__name']
        unique_together = ['category', 'document_type']

    def __str__(self):
        return f"{self.category.name} - {self.document_type.name}"
