from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db.models import Sum
from django.utils.translation import gettext_lazy as _
from django_fsm import FSMField, transition, ConcurrentTransitionMixin
from django.db import transaction
from decimal import Decimal
import uuid

from apps.core.models import Department
from apps.references.models import Supplier
from apps.products.models import ProductCategory, DocumentType
from apps.workflow.models import WorkflowTemplate, ApprovalInstance


class PurchaseRequest(ConcurrentTransitionMixin, models.Model):
    """Demande d'Achat - Purchase Request"""
    STATUS_CHOICES = [
        ('draft', _('Brouillon')),
        ('in_approval', _('En approbation')),
        ('approved', _('Approuvé')),
        ('rejected', _('Rejeté')),
    ]

    # Identifiers
    reference = models.CharField(max_length=100, unique=True, blank=True)
    
    # Relationships
    creator = models.ForeignKey(
         settings.AUTH_USER_MODEL, 
        on_delete=models.PROTECT, 
        related_name='created_requests',
        verbose_name=_("Créateur")
    )
    department = models.ForeignKey(
        Department, 
        on_delete=models.PROTECT,
        related_name='purchase_requests',
        verbose_name=_("Département")
    )
    workflow = models.ForeignKey(
        WorkflowTemplate,
        on_delete=models.PROTECT,
        related_name='purchase_requests',
        null=True,
        blank=True
    )
    
    # Status
    status = FSMField(default='draft', choices=STATUS_CHOICES, protected=True)
    
    # Metadata
    title = models.CharField(max_length=200, verbose_name=_("Titre"))
    description = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("Demande d'achat")
        verbose_name_plural = _("Demandes d'achat")
        ordering = ['-created_at']
        permissions = [
            ("can_approve_request", "Can approve purchase request"),
            ("can_force_edit_request", "Can force edit locked request"),
        ]

    def __str__(self):
        return f"{self.reference or 'DRAFT'} - {self.title}"

    def save(self, *args, **kwargs):
        if not self.department_id and self.creator_id:
            if self.creator.department:
                self.department = self.creator.department
            else:
                raise ValidationError(
                    _("L'utilisateur doit avoir un département assigné")
                )
        
        # Automatically assign active workflow if not set
        if not self.workflow_id:
            self.workflow = WorkflowTemplate.objects.filter(
                document_type='purchase_request',
                active=True
            ).first()
        
        if not self.reference and self.status == 'approved':
            self.reference = self._generate_reference()
            
        super().save(*args, **kwargs)

    def _generate_reference(self):
        """Generate unique reference number"""
        from django.utils import timezone
        year = timezone.now().year
        count = PurchaseRequest.objects.filter(
            reference__startswith=f'PR-{year}'
        ).count() + 1
        return f'PR-{year}-{count:05d}'

    # =============== Business Logic Methods ===============
    
    def get_total_amount(self):
        """Calculate total amount from lines"""
        return self.lines.aggregate(total=Sum('subtotal'))['total'] or 0

    def get_category_total(self, category):
        """Get total amount for specific category"""
        return self.lines.filter(category=category).aggregate(
            total=Sum('subtotal')
        )['total'] or 0

    def validate_category_limits(self):
        """
        Validate spending limits per category
        Returns dict with warnings and required documents
        Note: Purchase requests don't have suppliers, so we validate against global category limits
        """
        violations = {}
        
        # Group lines by category
        categories = self.lines.values('category').distinct()
        
        for cat_dict in categories:
            category = ProductCategory.objects.get(id=cat_dict['category'])
            
            current_total = self.get_category_total(category)
            
            # For purchase requests without suppliers, check against global spending limit
            # We calculate historical spending without supplier filtering
            from django.db.models import Sum
            from apps.purchase.models import PurchaseOrderLine, PurchaseRequestLine
            
            # Sum from approved Purchase Orders (all suppliers)
            po_total = PurchaseOrderLine.objects.filter(
                category=category,
                order__status='approved'
            ).aggregate(total=Sum('subtotal'))['total'] or 0
            
            # Sum from approved Purchase Requests without orders (all suppliers)
            pr_total = PurchaseRequestLine.objects.filter(
                category=category,
                request__status='approved',
                request__purchase_order__isnull=True
            ).exclude(request=self).aggregate(total=Sum('subtotal'))['total'] or 0
            
            historical = po_total + pr_total
            total = historical + current_total
            
            if total > category.spending_limit:
                violations[category.id] = {
                    'category': category,
                    'exceeded': True,
                    'current_amount': current_total,
                    'historical_amount': historical,
                    'total_amount': total,
                    'limit': category.spending_limit,
                    'warning_message': category.warning_message,
                    'required_documents': list(category.get_required_documents()),
                }
        
        return violations

    def check_required_documents(self):
        """Check if all required documents are attached"""
        violations = self.validate_category_limits()
        
        if not violations:
            return True
        
        required_doc_types = set()
        for violation in violations.values():
            for cat_doc in violation['required_documents']:
                required_doc_types.add(cat_doc.document_type_id)
        
        attached_doc_types = set(
            self.attachments.values_list('document_type_id', flat=True)
        )
        
        return required_doc_types.issubset(attached_doc_types)

    def can_edit(self, user):
        """Check if user can edit this request"""
        if user.has_perm('purchase.can_force_edit_request'):
            return True
        
        if self.status == 'draft' and user == self.creator:
            return True
        
        return False

    def get_approval_instance(self):
        """Get current approval instance"""
        from django.contrib.contenttypes.models import ContentType
        ct = ContentType.objects.get_for_model(self)
        
        return ApprovalInstance.objects.filter(
            content_type=ct,
            object_id=self.id
        ).order_by('-created_at').first()

    # =============== Custom Actions (moved from admin) ===============
    
    @classmethod
    def submit_multiple_for_approval(cls, queryset, user):
        """Submit multiple requests for approval"""
        success_list = []
        error_list = []
        
        for request in queryset.filter(status='draft'):
            try:
                with transaction.atomic():
                    request.submit_for_approval(user)
                    request.save()
                    success_list.append(request)
            except Exception as e:
                error_list.append((request, str(e)))
        
        return {'success': success_list, 'errors': error_list}

    @classmethod
    def return_multiple_to_draft(cls, queryset, user):
        """Return multiple requests to draft"""
        success_list = []
        error_list = []
        
        for request in queryset.exclude(status='draft'):
            try:
                with transaction.atomic():
                    request.return_to_draft(user)
                    request.save()
                    success_list.append(request)
            except Exception as e:
                error_list.append((request, str(e)))
        
        return {'success': success_list, 'errors': error_list}

    @classmethod
    def get_violations_report(cls, queryset):
        """Get category limit violations for multiple requests"""
        report = []
        
        for request in queryset:
            violations = request.validate_category_limits()
            report.append({
                'request': request,
                'violations': violations,
                'has_violations': bool(violations)
            })
        
        return report

    # =============== FSM Transitions ===============
    
    @transition(field=status, source='draft', target='in_approval')
    def submit_for_approval(self, user):
        """Submit request for approval workflow"""
        from django.utils import timezone
        
        violations = self.validate_category_limits()
        if violations and not self.check_required_documents():
            raise ValidationError(
                _("Tous les documents requis doivent être joints avant la soumission")
            )
        
        if not self.workflow:
            self.workflow = WorkflowTemplate.objects.filter(
                document_type='purchase_request',
                active=True
            ).first()
            
            if not self.workflow:
                raise ValidationError(
                    _("Aucun workflow actif trouvé pour les demandes d'achat")
                )
        
        self.submitted_at = timezone.now()
        self._create_approval_instance()

    @transition(field=status, source='in_approval', target='approved')
    def mark_approved(self, approver):
        """Mark as fully approved (called by workflow engine)"""
        from django.utils import timezone
        self.approved_at = timezone.now()

    @transition(field=status, source='in_approval', target='rejected')
    def mark_rejected(self, approver, reason):
        """Mark as rejected"""
        from django.utils import timezone
        self.rejected_at = timezone.now()

    @transition(field=status, source=['rejected', 'in_approval'], target='draft')
    def return_to_draft(self, user):
        """Return to draft for editing"""
        if user != self.creator:
            raise ValidationError(
                _("Seul le créateur peut retourner à l'état brouillon")
            )
        
        self.submitted_at = None
        self.rejected_at = None

    def _create_approval_instance(self):
        """Create approval instance when submitted"""
        approval_instance = ApprovalInstance.objects.create(
            content_object=self,
            workflow=self.workflow,
            current_step_sequence=0
        )
        
        approval_instance.advance_to_next_step()
        return approval_instance

class PurchaseRequestLine(models.Model):
    """Purchase Request Line Item"""
    request = models.ForeignKey(
        PurchaseRequest, 
        on_delete=models.CASCADE, 
        related_name='lines'
    )
    sequence = models.IntegerField(default=0)
    
    product_description = models.CharField(
        max_length=500, 
        verbose_name=_("Description")
    )
    category = models.ForeignKey(
        ProductCategory, 
        on_delete=models.PROTECT,
        verbose_name=_("Catégorie")
    )
    
    quantity = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        verbose_name=_("Quantité")
    )
    unit_price = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        verbose_name=_("Prix unitaire")
    )
    subtotal = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        editable=False
    )
    
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Ligne de demande")
        verbose_name_plural = _("Lignes de demande")
        ordering = ['request', 'sequence']

    def __str__(self):
        return f"{self.request.reference or 'DRAFT'} - {self.product_description}"

    def save(self, *args, **kwargs):
        self.subtotal = self.quantity * self.unit_price
        super().save(*args, **kwargs)

    def clean(self):
        if self.request.status != 'draft':
            raise ValidationError(
                _("Impossible de modifier une demande verrouillée")
            )

class RequestAttachment(models.Model):
    """Document attachments for purchase requests"""
    request = models.ForeignKey(
        PurchaseRequest, 
        on_delete=models.CASCADE, 
        related_name='attachments'
    )
    document_type = models.ForeignKey(
        DocumentType, 
        on_delete=models.PROTECT,
        verbose_name=_("Type de document")
    )
    file = models.FileField(
        upload_to='purchase_requests/%Y/%m/', 
        verbose_name=_("Fichier")
    )
    filename = models.CharField(max_length=255)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = _("Pièce jointe")
        verbose_name_plural = _("Pièces jointes")
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.request} - {self.document_type.name}"

    def save(self, *args, **kwargs):
        if not self.filename:
            self.filename = self.file.name
        super().save(*args, **kwargs)

class PurchaseOrder(ConcurrentTransitionMixin, models.Model):
    """Bon de Commande - Purchase Order"""
    STATUS_CHOICES = [
        ('draft', _('Brouillon')),
        ('in_approval', _('En approbation')),
        ('approved', _('Approuvé')),
        ('rejected', _('Rejeté')),
    ]

    # Identifiers
    order_number = models.CharField(
        max_length=100, 
        unique=True, 
        blank=True, 
        null=True
    )
    reference = models.CharField(max_length=100, unique=True, blank=True)
    
    # Relationships
    creator = models.ForeignKey(
         settings.AUTH_USER_MODEL, 
        on_delete=models.PROTECT, 
        related_name='created_orders',
        verbose_name=_("Créateur")
    )
    department = models.ForeignKey(
        Department, 
        on_delete=models.PROTECT,
        related_name='purchase_orders',
        verbose_name=_("Département")
    )
    supplier = models.ForeignKey(
        Supplier, 
        on_delete=models.PROTECT,
        related_name='purchase_orders',
        verbose_name=_("Fournisseur")
    )
    purchase_request = models.ForeignKey(
        PurchaseRequest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='purchase_order',
        verbose_name=_("Demande d'achat")
    )
    workflow = models.ForeignKey(
        WorkflowTemplate,
        on_delete=models.PROTECT,
        related_name='purchase_orders',
        null=True,
        blank=True
    )
    
    # Status
    status = FSMField(default='draft', choices=STATUS_CHOICES, protected=True)
    
    # Metadata
    title = models.CharField(max_length=200, verbose_name=_("Titre"))
    description = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    
    # Financial fields
    remise = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        blank=True,
        null=True,
        verbose_name=_("Remise")
    )
    tva_enabled = models.BooleanField(
        default=True,
        verbose_name=_("TVA activée")
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("Bon de commande")
        verbose_name_plural = _("Bons de commande")
        ordering = ['-created_at']
        permissions = [
            ("can_approve_order", "Can approve purchase order"),
            ("can_force_edit_order", "Can force edit locked order"),
        ]

    def __str__(self):
        return f"{self.order_number or self.reference or 'DRAFT'} - {self.title}"

    def save(self, *args, **kwargs):
        if not self.department_id and self.creator_id:
            if self.creator.department:
                self.department = self.creator.department
            else:
                raise ValidationError(
                    _("L'utilisateur doit avoir un département assigné")
                )
        
        if not self.reference:
            self.reference = self._generate_reference()
        
        super().save(*args, **kwargs)

    def _generate_reference(self):
        """Generate unique reference number for draft"""
        return f'PO-DRAFT-{uuid.uuid4().hex[:8].upper()}'

    def _generate_order_number(self):
        """Generate unique order number when approved"""
        from django.utils import timezone
        year = timezone.now().year
        count = PurchaseOrder.objects.filter(
            order_number__startswith=f'BC-{year}'
        ).exclude(order_number__isnull=True).count() + 1
        return f'BC-{year}-{count:05d}'

    # =============== Business Logic Methods ===============
    
    def calculate_discount_amount(self, base_amount):
        """Calculate discount amount based on remise value
        If remise < 100: treat as percentage
        If remise >= 100: treat as absolute value
        """
        if not self.remise or self.remise == 0:
            return Decimal('0')
        
        if self.remise < 100:
            # Percentage discount
            return base_amount * (self.remise / Decimal('100'))
        else:
            # Absolute value discount
            return min(self.remise, base_amount)  # Don't exceed base amount

    def get_subtotal_from_lines(self):
        """Get total from all lines (before order-level discount and TVA)"""
        total = Decimal('0')
        for line in self.lines.all():
            # Sum line totals BEFORE TVA (HT only)
            total += line.get_line_total_before_tva()
        return total

    def get_total_before_tva(self):
        """Calculate order total after order-level discount but before TVA"""
        base_amount = self.get_subtotal_from_lines()
        discount = self.calculate_discount_amount(base_amount)
        return base_amount - discount

    def get_order_tva_amount(self):
        """Calculate TVA amount for the entire order by summing TVA from all lines"""
        # If order-level TVA is disabled, return 0 regardless of line TVA settings
        if not self.tva_enabled:
            return Decimal('0')
        # If order-level TVA is enabled, sum TVA from all lines
        # Each line checks its own tva_enabled flag
        total_tva = Decimal('0')
        for line in self.lines.all():
            total_tva += line.get_line_tva_amount()
        return total_tva

    def get_total_amount(self):
        """Calculate final total amount including order-level discount and TVA"""
        return self.get_total_before_tva() + self.get_order_tva_amount()

    def get_category_total(self, category):
        """Get total amount for specific category"""
        return self.lines.filter(category=category).aggregate(
            total=Sum('subtotal')
        )['total'] or 0

    def validate_category_limits(self):
        """Validate spending limits per category"""
        violations = {}
        
        categories = self.lines.values('category').distinct()
        
        for cat_dict in categories:
            category = ProductCategory.objects.get(id=cat_dict['category'])
            
            current_total = self.get_category_total(category)
            
            limit_check = category.check_limit_exceeded(
                self.supplier,
                current_total,
                exclude_order=self
            )
            
            if limit_check['exceeded']:
                violations[category.id] = {
                    'category': category,
                    **limit_check,
                    'required_documents': list(category.get_required_documents()),
                }
        
        return violations

    def check_required_documents(self):
        """Check if all required documents are attached"""
        violations = self.validate_category_limits()
        
        if not violations:
            return True
        
        required_doc_types = set()
        for violation in violations.values():
            for cat_doc in violation['required_documents']:
                required_doc_types.add(cat_doc.document_type_id)
        
        attached_doc_types = set(
            self.attachments.values_list('document_type_id', flat=True)
        )
        
        return required_doc_types.issubset(attached_doc_types)

    def can_edit(self, user):
        """Check if user can edit this order"""
        if user.has_perm('purchase.can_force_edit_order'):
            return True
        
        if self.status == 'draft' and user == self.creator:
            return True
        
        return False

    def get_approval_instance(self):
        """Get current approval instance"""
        from django.contrib.contenttypes.models import ContentType
        ct = ContentType.objects.get_for_model(self)
        
        return ApprovalInstance.objects.filter(
            content_type=ct,
            object_id=self.id
        ).order_by('-created_at').first()

    # =============== Custom Actions (moved from admin) ===============
    
    @classmethod
    def create_from_request(cls, purchase_request, user):
        """Create Purchase Order from approved Purchase Request"""
        if purchase_request.status != 'approved':
            raise ValidationError(
                _("Seules les demandes approuvées peuvent être converties")
            )
        
        if hasattr(purchase_request, 'purchase_order') and \
           purchase_request.purchase_order.exists():
            raise ValidationError(
                _("Cette demande a déjà un bon de commande")
            )
        
        # Note: Purchase requests don't have suppliers, so supplier must be set separately on the order
        order = cls.objects.create(
            creator=user,
            department=purchase_request.department,
            purchase_request=purchase_request,
            title=purchase_request.title,
            description=purchase_request.description,
            notes=purchase_request.notes,
        )
        
        for req_line in purchase_request.lines.all():
            PurchaseOrderLine.objects.create(
                order=order,
                sequence=req_line.sequence,
                product_description=req_line.product_description,
                category=req_line.category,
                quantity=req_line.quantity,
                unit_price=req_line.unit_price,
                notes=req_line.notes,
            )
        
        return order

    @classmethod
    def submit_multiple_for_approval(cls, queryset, user):
        """Submit multiple orders for approval"""
        success_list = []
        error_list = []
        
        for order in queryset.filter(status='draft'):
            try:
                with transaction.atomic():
                    order.submit_for_approval(user)
                    order.save()
                    success_list.append(order)
            except Exception as e:
                error_list.append((order, str(e)))
        
        return {'success': success_list, 'errors': error_list}

    @classmethod
    def return_multiple_to_draft(cls, queryset, user):
        """Return multiple orders to draft"""
        success_list = []
        error_list = []
        
        for order in queryset.exclude(status='draft'):
            try:
                with transaction.atomic():
                    order.return_to_draft(user)
                    order.save()
                    success_list.append(order)
            except Exception as e:
                error_list.append((order, str(e)))
        
        return {'success': success_list, 'errors': error_list}

    @classmethod
    def get_violations_report(cls, queryset):
        """Get category limit violations for multiple orders"""
        report = []
        
        for order in queryset:
            violations = order.validate_category_limits()
            report.append({
                'order': order,
                'violations': violations,
                'has_violations': bool(violations)
            })
        
        return report

    # =============== FSM Transitions ===============
    
    @transition(field=status, source='draft', target='in_approval')
    def submit_for_approval(self, user):
        """Submit order for approval workflow"""
        from django.utils import timezone
        
        violations = self.validate_category_limits()
        if violations and not self.check_required_documents():
            raise ValidationError(
                _("Tous les documents requis doivent être joints avant la soumission")
            )
        
        if not self.workflow:
            self.workflow = WorkflowTemplate.objects.filter(
                document_type='purchase_order',
                active=True
            ).first()
            
            if not self.workflow:
                raise ValidationError(
                    _("Aucun workflow actif trouvé pour les bons de commande")
                )
        
        self.submitted_at = timezone.now()
        self._create_approval_instance()

    @transition(field=status, source='in_approval', target='approved')
    def mark_approved(self, approver):
        """Mark as fully approved and generate order number"""
        from django.utils import timezone
        
        self.approved_at = timezone.now()
        
        if not self.order_number:
            self.order_number = self._generate_order_number()

    @transition(field=status, source='in_approval', target='rejected')
    def mark_rejected(self, approver, reason):
        """Mark as rejected"""
        from django.utils import timezone
        self.rejected_at = timezone.now()

    @transition(field=status, source=['rejected', 'in_approval'], target='draft')
    def return_to_draft(self, user):
        """Return to draft for editing"""
        if user != self.creator:
            raise ValidationError(
                _("Seul le créateur peut retourner à l'état brouillon")
            )
        
        self.submitted_at = None
        self.rejected_at = None

    def _create_approval_instance(self):
        """Create approval instance when submitted"""
        approval_instance = ApprovalInstance.objects.create(
            content_object=self,
            workflow=self.workflow,
            current_step_sequence=0
        )
        
        approval_instance.advance_to_next_step()
        return approval_instance

class PurchaseOrderLine(models.Model):
    """Purchase Order Line Item"""
    order = models.ForeignKey(
        PurchaseOrder, 
        on_delete=models.CASCADE, 
        related_name='lines'
    )
    sequence = models.IntegerField(default=0)
    
    product_description = models.CharField(
        max_length=500, 
        verbose_name=_("Description")
    )
    category = models.ForeignKey(
        ProductCategory, 
        on_delete=models.PROTECT,
        verbose_name=_("Catégorie")
    )
    
    quantity = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        verbose_name=_("Quantité")
    )
    unit_price = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        verbose_name=_("Prix unitaire")
    )
    subtotal = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        editable=False
    )
    
    # Financial fields
    remise = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        blank=True,
        null=True,
        verbose_name=_("Remise")
    )
    tva_enabled = models.BooleanField(
        default=True,
        verbose_name=_("TVA activée")
    )
    
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Ligne de commande")
        verbose_name_plural = _("Lignes de commande")
        ordering = ['order', 'sequence']

    def __str__(self):
        return f"{self.order.order_number or 'DRAFT'} - {self.product_description}"

    def calculate_discount_amount(self, base_amount):
        """Calculate discount amount based on remise value
        If remise < 100: treat as percentage
        If remise >= 100: treat as absolute value
        """
        if not self.remise or self.remise == 0:
            return Decimal('0')
        
        if self.remise < 100:
            # Percentage discount
            return base_amount * (self.remise / Decimal('100'))
        else:
            # Absolute value discount
            return min(self.remise, base_amount)  # Don't exceed base amount

    def get_line_total_before_tva(self):
        """Calculate line total after discount but before TVA"""
        base_amount = self.quantity * self.unit_price
        discount = self.calculate_discount_amount(base_amount)
        return base_amount - discount

    def get_line_tva_amount(self):
        """Calculate TVA amount for this line (19%)"""
        if not self.tva_enabled:
            return Decimal('0')
        return self.get_line_total_before_tva() * Decimal('0.19')

    def get_line_total_with_tva(self):
        """Calculate final line total including TVA"""
        return self.get_line_total_before_tva() + self.get_line_tva_amount()

    def save(self, *args, **kwargs):
        # Calculate base subtotal (before discount and TVA)
        self.subtotal = self.quantity * self.unit_price
        super().save(*args, **kwargs)

    def clean(self):
        if self.order.status != 'draft':
            raise ValidationError(
                _("Impossible de modifier une commande verrouillée")
            )

class OrderAttachment(models.Model):
    """Document attachments for purchase orders"""
    order = models.ForeignKey(
        PurchaseOrder, 
        on_delete=models.CASCADE, 
        related_name='attachments'
    )
    document_type = models.ForeignKey(
        DocumentType, 
        on_delete=models.PROTECT,
        verbose_name=_("Type de document")
    )
    file = models.FileField(
        upload_to='purchase_orders/%Y/%m/', 
        verbose_name=_("Fichier")
    )
    filename = models.CharField(max_length=255)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = _("Pièce jointe")
        verbose_name_plural = _("Pièces jointes")
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.order} - {self.document_type.name}"

    def save(self, *args, **kwargs):
        if not self.filename:
            self.filename = self.file.name
        super().save(*args, **kwargs)
