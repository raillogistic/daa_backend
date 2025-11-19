from django.db import models
from django.utils.translation import gettext_lazy as _


class DocumentType(models.Model):
    """Required document types for validation"""
    name = models.CharField(max_length=200, verbose_name=_("Type de document"))
    code = models.CharField(max_length=50, unique=True,null=True, blank=True)
    description = models.TextField(blank=True, null=True)
    is_invoice = models.BooleanField(
        default=False,
        verbose_name=_("Est une facture"),
        help_text=_("Cocher si ce type de document est une facture")
    )
    is_required_in_paiement_request = models.BooleanField(
        default=False,
        verbose_name=_("Requis pour les demandes de paiement"),
        help_text=_("Cocher si ce document est requis pour soumettre une demande de paiement")
    )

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
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'products'
        verbose_name = _("Catégorie de produit")
        verbose_name_plural = _("Catégories de produits")
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_required_documents(self, total_amount=None):
        """
        Get list of required documents for this category.
        If total_amount is provided and spending_limits exist, returns documents based on spending limit thresholds.
        Otherwise, returns all required documents from CategoryDocument (backward compatibility).
        
        Returns CategoryDocument queryset for backward compatibility with existing code.
        """
        # If using new spending limit system, check thresholds
        if total_amount is not None and self.spending_limits.exists():
            # Get all spending limits that are exceeded, ordered by threshold (ascending)
            exceeded_limits = self.spending_limits.filter(
                amount_threshold__lte=total_amount
            ).order_by('amount_threshold')
            
            # Collect all required document types from all exceeded limits
            required_doc_ids = set()
            for limit in exceeded_limits:
                # Get document types through the through model
                doc_ids = limit.limit_documents.values_list('document_type_id', flat=True)
                required_doc_ids.update(doc_ids)
            
            # Return CategoryDocument objects for the required document types
            # Create CategoryDocument entries if they don't exist (for compatibility)
            if required_doc_ids:
                # Get or create CategoryDocument entries for these document types
                for doc_id in required_doc_ids:
                    CategoryDocument.objects.get_or_create(
                        category=self,
                        document_type_id=doc_id,
                        defaults={'required': True, 'order': 0}
                    )
                
                return CategoryDocument.objects.filter(
                    category=self,
                    document_type_id__in=required_doc_ids,
                    required=True
                )
            return CategoryDocument.objects.none()
        
        # Fallback to old system (CategoryDocument)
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
        """
        Check if spending limit is exceeded and documents are required.
        Uses new CategorySpendingLimit system if available, otherwise falls back to old spending_limit field.
        
        In the new system, 'exceeded' means that documents are required (not that the order is blocked).
        """
        historical = self.calculate_spending_with_supplier(
            supplier, 
            exclude_request=exclude_request,
            exclude_order=exclude_order
        )
        total = historical + current_amount
        
        # Check if using new multi-level spending limit system
        if self.spending_limits.exists():
            # Get all spending limits that are applicable (threshold <= total)
            applicable_limits = self.spending_limits.filter(
                amount_threshold__lte=total
            ).order_by('amount_threshold')
            
            # If any limits are applicable, documents are required
            if applicable_limits.exists():
                # Get the highest threshold that was exceeded
                highest_limit = applicable_limits.last()
                return {
                    'exceeded': True,  # Documents are required
                    'current_amount': current_amount,
                    'historical_amount': historical,
                    'total_amount': total,
                    'limit': highest_limit.amount_threshold,  # Highest threshold exceeded
                    'warning_message': self.warning_message or highest_limit.description,
                    'exceeded_limits': list(applicable_limits.values('id', 'amount_threshold', 'description')),
                }
            else:
                # No limits applicable, no documents required
                return {
                    'exceeded': False,
                    'current_amount': current_amount,
                    'historical_amount': historical,
                    'total_amount': total,
                    'limit': None,
                    'warning_message': None,
                    'exceeded_limits': [],
                }
        else:
            # Fallback to old system (single spending_limit field)
            # In old system, exceeded means limit is exceeded (may block order)
            return {
                'exceeded': total > self.spending_limit,
                'current_amount': current_amount,
                'historical_amount': historical,
                'total_amount': total,
                'limit': self.spending_limit,
                'warning_message': self.warning_message,
                'exceeded_limits': [],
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

class CategorySpendingLimit(models.Model):
    """Multiple spending limit thresholds for a category, each with specific required documents"""
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.CASCADE,
        related_name='spending_limits',
        verbose_name=_("Catégorie")
    )
    amount_threshold = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        verbose_name=_("Seuil de montant"),
        help_text=_("Montant minimum pour que ce seuil s'applique")
    )
    required_documents = models.ManyToManyField(
        DocumentType,
        through='CategorySpendingLimitDocument',
        related_name='spending_limits',
        verbose_name=_("Documents requis")
    )
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Description"),
        help_text=_("Description de ce seuil de dépense")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'products'
        verbose_name = _("Seuil de dépense de catégorie")
        verbose_name_plural = _("Seuils de dépense de catégorie")
        ordering = ['category', 'amount_threshold']
        unique_together = ['category', 'amount_threshold']

    def __str__(self):
        return f"{self.category.name} - {self.amount_threshold:,.2f} DA"

class CategorySpendingLimitDocument(models.Model):
    """Link between spending limit thresholds and required documents"""
    spending_limit = models.ForeignKey(
        CategorySpendingLimit,
        on_delete=models.CASCADE,
        related_name='limit_documents'
    )
    document_type = models.ForeignKey(
        DocumentType,
        on_delete=models.CASCADE,
        related_name='spending_limit_documents'
    )
    order = models.IntegerField(
        default=0,
        verbose_name=_("Ordre")
    )

    class Meta:
        app_label = 'products'
        verbose_name = _("Document requis pour seuil")
        verbose_name_plural = _("Documents requis pour seuils")
        ordering = ['spending_limit', 'order', 'document_type__name']
        unique_together = ['spending_limit', 'document_type']

    def __str__(self):
        return f"{self.spending_limit} - {self.document_type.name}"


class DocumentSignatureTemplate(models.Model):
    """Template for document signatures - one active template per document type"""
    DOCUMENT_TYPE_CHOICES = [
        ('purchase_request', _('Demande d\'Achat')),
        ('purchase_order', _('Bon de Commande')),
        ('payment_request', _('Demande de Paiement')),
    ]
    
    document_type = models.CharField(
        max_length=50,
        choices=DOCUMENT_TYPE_CHOICES,
        verbose_name=_("Type de document")
    )
    name = models.CharField(
        max_length=200,
        verbose_name=_("Nom du template"),
        help_text=_("Nom pour identifier ce template de signatures")
    )
    active = models.BooleanField(
        default=False,
        verbose_name=_("Actif"),
        help_text=_("Seul un template peut être actif par type de document")
    )
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Description")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'products'
        verbose_name = _("Template de signatures")
        verbose_name_plural = _("Templates de signatures")
        ordering = ['document_type', '-active', 'name']

    def __str__(self):
        status = "✓" if self.active else ""
        return f"{status} {self.get_document_type_display()} - {self.name}"

    def save(self, *args, **kwargs):
        """Ensure only one active template per document type"""
        if self.active:
            # Deactivate all other templates for this document type
            DocumentSignatureTemplate.objects.filter(
                document_type=self.document_type,
                active=True
            ).exclude(pk=self.pk).update(active=False)
        super().save(*args, **kwargs)

    def get_signatures_ordered(self):
        """Get all signatures for this template ordered by their order field"""
        return self.signatures.all().order_by('order')


class DocumentSignature(models.Model):
    """Individual signature within a template"""
    template = models.ForeignKey(
        DocumentSignatureTemplate,
        on_delete=models.CASCADE,
        related_name='signatures',
        verbose_name=_("Template")
    )
    label = models.CharField(
        max_length=200,
        verbose_name=_("Label de la signature"),
        help_text=_("Ex: Directeur des achats, Directeur général")
    )
    order = models.IntegerField(
        default=0,
        verbose_name=_("Ordre"),
        help_text=_("Ordre d'affichage des signatures")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'products'
        verbose_name = _("Signature")
        verbose_name_plural = _("Signatures")
        ordering = ['template', 'order', 'label']
        unique_together = ['template', 'order']

    def __str__(self):
        return f"{self.template.get_document_type_display()} - {self.label} (Ordre: {self.order})"