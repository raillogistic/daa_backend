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
from apps.references.models import Supplier, DynamicStatus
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
    reference = models.CharField(max_length=100, unique=True, blank=True, null=True)
    request_number = models.CharField(
        max_length=100, 
        unique=True, 
        blank=True, 
        null=True,
        verbose_name=_("Numéro de demande")
    )
    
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
    completion_status = models.ForeignKey(
        DynamicStatus,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='purchase_requests',
        verbose_name=_("Statut de complétion"),
        help_text=_("Statut de complétion dynamique (uniquement pour les demandes validées)")
    )
    
    # Metadata
    title = models.CharField(max_length=200, blank=True, null=True, verbose_name=_("Titre"))
    description = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    
    # Additional fields
    delivery_deadline = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name=_("Délai de réception"),
        help_text=_("Délai prévu pour la réception")
    )
    reception_location = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name=_("Lieu de réception"),
        help_text=_("Lieu où la réception doit avoir lieu")
    )
    purchase_source = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name=_("Source d'achat"),
        help_text=_("Source ou origine de l'achat")
    )
    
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
        title_str = self.title or 'Sans titre'
        return f"{self.request_number or self.reference or 'DRAFT'} - {title_str}"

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
        
        # Generate reference for draft status
        if not self.reference and self.status == 'draft':
            self.reference = self._generate_reference()
            
        super().save(*args, **kwargs)

    def _generate_reference(self):
        """Generate unique reference number for draft"""
        return f'PR-DRAFT-{uuid.uuid4().hex[:8].upper()}'
    
    def _generate_request_number(self):
        """Generate unique request number with department format: DA-{DEPARTMENT_SHORTCUT}-{YEAR}-{SEQUENCE}"""
        from django.utils import timezone
        
        if not self.department:
            raise ValidationError(_("Le département est requis pour générer le numéro de demande"))
        
        if not self.department.shortcut:
            raise ValidationError(_("Le département doit avoir un raccourci pour générer le numéro de demande"))
        
        year = timezone.now().year
        dept_shortcut = self.department.shortcut.upper()
        prefix = f'DA-{dept_shortcut}-{year}'
        
        # Count existing requests for this department and year
        count = PurchaseRequest.objects.filter(
            request_number__startswith=prefix
        ).exclude(request_number__isnull=True).exclude(request_number='').count() + 1
        
        return f'{prefix}-{count:04d}'

    # =============== Business Logic Methods ===============
    
    def get_total_amount(self):
        """Calculate total amount from lines"""
        return self.lines.aggregate(total=Sum('subtotal'))['total'] or 0
    
    @property
    def total_estimative_price(self):
        """Calculate total estimative price from all lines"""
        return self.get_total_amount()

    def validate_category_limits(self):
        """
        Validate spending limits per category
        Returns empty dict since purchase request lines don't have categories
        """
        # Purchase request lines don't have categories, so no validation needed
        return {}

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
        
        # Check if request has lines
        if not self.lines.exists():
            raise ValidationError(
                _("Impossible de soumettre une demande d'achat sans lignes")
            )
        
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
        
        # Note: request_number will be generated after the first approval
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
    
    quantity = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        default=1,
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
        # Auto-assign sequence if not set
        if self.sequence == 0 and self.request_id:
            from django.db.models import Max
            # Get the max sequence for this request, excluding current line if it exists
            filter_kwargs = {'request_id': self.request_id}
            if self.pk:
                max_sequence = PurchaseRequestLine.objects.filter(
                    **filter_kwargs
                ).exclude(id=self.pk).aggregate(
                    max_seq=Max('sequence')
                )['max_seq'] or 0
            else:
                max_sequence = PurchaseRequestLine.objects.filter(
                    **filter_kwargs
                ).aggregate(
                    max_seq=Max('sequence')
                )['max_seq'] or 0
            self.sequence = max_sequence + 1
        
        # Calculate subtotal only if unit_price is provided
        if self.unit_price is not None:
            self.subtotal = self.quantity * self.unit_price
        else:
            self.subtotal = 0
        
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
    purchase_requests = models.ManyToManyField(
        PurchaseRequest,
        blank=True,
        related_name='purchase_orders',
        verbose_name=_("Demandes d'achat")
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
    title = models.CharField(max_length=200, blank=True, null=True, verbose_name=_("Titre"))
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
        title_str = self.title or 'Sans titre'
        return f"{self.order_number or self.reference or 'DRAFT'} - {title_str}"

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

    @property
    def delivery_progress(self):
        """Calculate delivery progress percentage based on received quantities"""
        lines = self.lines.all()
        if not lines.exists():
            return 0
        
        total_quantity = Decimal('0')
        total_received = Decimal('0')
        
        for line in lines:
            total_quantity += line.quantity
            total_received += line.received_quantity
        
        if total_quantity == 0:
            return 0
        
        progress = (total_received / total_quantity) * 100
        return min(100, float(progress))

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
                # Get required documents based on total amount (for multi-level limits)
                required_docs = category.get_required_documents(total_amount=limit_check['total_amount'])
                violations[category.id] = {
                    'category': category,
                    **limit_check,
                    'required_documents': list(required_docs),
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
        
        # Note: With ManyToMany, a purchase request can be linked to multiple orders
        # So we don't check if it already has an order
        
        # Note: Purchase requests don't have suppliers, so supplier must be set separately on the order
        order = cls.objects.create(
            creator=user,
            department=purchase_request.department,
            title=purchase_request.title,
            description=purchase_request.description,
            notes=purchase_request.notes,
        )
        
        # Add the purchase request to the many-to-many relationship
        order.purchase_requests.add(purchase_request)
        
        for req_line in purchase_request.lines.all():
            PurchaseOrderLine.objects.create(
                order=order,
                sequence=req_line.sequence,
                product_description=req_line.product_description,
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
        
        # Check if order has lines
        if not self.lines.exists():
            raise ValidationError(
                _("Impossible de soumettre un bon de commande sans lignes")
            )
        
        violations = self.validate_category_limits()
        if violations and not self.check_required_documents():
            raise ValidationError(
                _("Tous les documents requis doivent être joints avant la soumission")
            )
        
        if not self.workflow:
            # Get the active workflow for purchase orders
            self.workflow = WorkflowTemplate.objects.filter(
                document_type='purchase_order',
                active=True,
                is_deleted=False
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
        verbose_name=_("Catégorie"),
        null=True,
        blank=True
    )
    
    quantity = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        default=1,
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
    
    # Delivery tracking
    received_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name=_("Quantité reçue"),
        help_text=_("Quantité totale reçue pour cette ligne")
    )
    
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def get_remaining_quantity(self):
        """Calculate remaining quantity to be received"""
        return max(Decimal('0'), self.quantity - self.received_quantity)
    
    def is_fully_received(self):
        """Check if line is fully received"""
        return self.received_quantity >= self.quantity
    
    def is_partially_received(self):
        """Check if line is partially received"""
        return self.received_quantity > 0 and self.received_quantity < self.quantity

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
        # Auto-assign sequence if not set (only for new records)
        if not self.pk and self.sequence == 0 and self.order_id:
            from django.db.models import Max
            # Get the max sequence for this order
            max_sequence = PurchaseOrderLine.objects.filter(
                order_id=self.order_id
            ).aggregate(
                max_seq=Max('sequence')
            )['max_seq'] or 0
            self.sequence = max_sequence + 1
        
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

class DeliveryConfirmation(models.Model):
    """Delivery Confirmation - tracks individual deliveries for purchase order lines"""
    order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='delivery_confirmations',
        verbose_name=_("Bon de commande")
    )
    line = models.ForeignKey(
        PurchaseOrderLine,
        on_delete=models.CASCADE,
        related_name='delivery_confirmations',
        verbose_name=_("Ligne de commande")
    )
    received_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name=_("Quantité reçue"),
        help_text=_("Quantité reçue lors de cette livraison")
    )
    received_date = models.DateField(
        verbose_name=_("Date de réception"),
        help_text=_("Date à laquelle la livraison a été reçue")
    )
    delivery_note_number = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_("Numéro de bon de livraison"),
        help_text=_("Numéro du bon de livraison fourni par le fournisseur")
    )
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='confirmed_deliveries',
        verbose_name=_("Confirmé par")
    )
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Notes"),
        help_text=_("Notes sur cette livraison")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Confirmation de livraison")
        verbose_name_plural = _("Confirmations de livraison")
        ordering = ['-received_date', '-created_at']

    def __str__(self):
        return f"{self.order.order_number or 'DRAFT'} - {self.line.product_description} - {self.received_quantity} - {self.received_date}"

    def clean(self):
        """Validate delivery confirmation"""
        if self.received_quantity <= 0:
            raise ValidationError(_("La quantité reçue doit être supérieure à 0"))
        
        # Calculate total received quantity including this confirmation
        total_received = self.line.delivery_confirmations.exclude(
            id=self.id if self.id else None
        ).aggregate(
            total=models.Sum('received_quantity')
        )['total'] or Decimal('0')
        
        total_received += self.received_quantity
        
        if total_received > self.line.quantity:
            raise ValidationError(
                _("La quantité totale reçue ne peut pas dépasser la quantité commandée. "
                  f"Quantité commandée: {self.line.quantity}, "
                  f"Quantité déjà reçue: {total_received - self.received_quantity}, "
                  f"Cette livraison: {self.received_quantity}")
            )
    
    def save(self, *args, **kwargs):
        """Update line's received_quantity when saving delivery confirmation"""
        self.full_clean()
        
        # Store the old received_quantity if updating
        old_received_quantity = None
        if self.id:
            try:
                old_confirmation = DeliveryConfirmation.objects.get(id=self.id)
                old_received_quantity = old_confirmation.received_quantity
            except DeliveryConfirmation.DoesNotExist:
                pass
        
        # Save the confirmation first
        super().save(*args, **kwargs)
        
        # Recalculate total received quantity for this line from scratch
        total_received = DeliveryConfirmation.objects.filter(
            line=self.line
        ).aggregate(
            total=models.Sum('received_quantity')
        )['total'] or Decimal('0')
        
        # Update the line's received_quantity
        self.line.received_quantity = total_received
        self.line.save(update_fields=['received_quantity'])
    
    def delete(self, *args, **kwargs):
        """Update line's received_quantity when deleting delivery confirmation"""
        line = self.line
        
        super().delete(*args, **kwargs)
        
        # Recalculate total received quantity for this line
        total_received = DeliveryConfirmation.objects.filter(
            line=line
        ).aggregate(
            total=models.Sum('received_quantity')
        )['total'] or Decimal('0')
        
        line.received_quantity = total_received
        line.save(update_fields=['received_quantity'])

class DeliveryNote(models.Model):
    """Delivery Note - tracks delivery notes for purchase orders"""
    order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='delivery_notes',
        verbose_name=_("Bon de commande")
    )
    note_number = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_("Numéro de bon de livraison"),
        help_text=_("Numéro du bon de livraison fourni par le fournisseur")
    )
    delivery_date = models.DateField(
        verbose_name=_("Date de livraison"),
        help_text=_("Date de livraison")
    )
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Notes"),
        help_text=_("Notes sur cette livraison")
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_delivery_notes',
        verbose_name=_("Créé par")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Bon de livraison")
        verbose_name_plural = _("Bons de livraison")
        ordering = ['-delivery_date', '-created_at']

    def __str__(self):
        return f"{self.order.order_number or 'DRAFT'} - {self.note_number or 'N/A'} - {self.delivery_date}"


class PaymentRequest(ConcurrentTransitionMixin, models.Model):
    """Demande de Paiement - Payment Request"""
    STATUS_CHOICES = [
        ('draft', _('Brouillon')),
        ('in_approval', _('En approbation')),
        ('approved', _('Approuvé')),
        ('rejected', _('Rejeté')),
    ]

    MODE_REGLEMENT_CHOICES = [
        ('cheque', _('Chèque')),
        ('virement', _('Virement bancaire')),
        ('espece', _('Espèce')),
        ('carte', _('Carte bancaire')),
        ('autre', _('Autre')),
    ]

    # Identifiers
    reference = models.CharField(max_length=100, unique=True, blank=True, null=True)
    request_number = models.CharField(
        max_length=100, 
        unique=True, 
        blank=True, 
        null=True,
        verbose_name=_("Numéro de demande")
    )
    
    # Relationships
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.PROTECT, 
        related_name='created_payment_requests',
        verbose_name=_("Créateur")
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name='payment_requests',
        verbose_name=_("Fournisseur")
    )
    workflow = models.ForeignKey(
        WorkflowTemplate,
        on_delete=models.PROTECT,
        related_name='payment_requests',
        null=True,
        blank=True
    )
    
    # Status
    status = FSMField(default='draft', choices=STATUS_CHOICES, protected=True)
    
    # Fields
    date = models.DateField(verbose_name=_("Date"))
    mode_de_reglement = models.CharField(
        max_length=50,
        choices=MODE_REGLEMENT_CHOICES,
        verbose_name=_("Mode de règlement")
    )
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("Demande de paiement")
        verbose_name_plural = _("Demandes de paiement")
        ordering = ['-created_at']
        permissions = [
            ("can_approve_payment_request", "Can approve payment request"),
            ("can_force_edit_payment_request", "Can force edit locked payment request"),
        ]

    def __str__(self):
        return f"{self.request_number or self.reference or 'DRAFT'} - {self.supplier.name if self.supplier else 'N/A'}"

    def save(self, *args, **kwargs):
        # Automatically assign active workflow if not set
        if not self.workflow_id:
            self.workflow = WorkflowTemplate.objects.filter(
                document_type='payment_request',
                active=True
            ).first()
        
        # Generate reference for draft status
        if not self.reference and self.status == 'draft':
            self.reference = self._generate_reference()
            
        super().save(*args, **kwargs)

    def _generate_reference(self):
        """Generate unique reference number for draft"""
        return f'DP-DRAFT-{uuid.uuid4().hex[:8].upper()}'
    
    def _generate_request_number(self):
        """Generate unique request number with department format: DP-{DEPARTMENT_SHORTCUT}-{YEAR}-{SEQUENCE}"""
        from django.utils import timezone
        
        # Get department from creator
        if not self.creator:
            raise ValidationError(_("Le créateur est requis pour générer le numéro de demande"))
        
        if not self.creator.department:
            raise ValidationError(_("Le créateur doit avoir un département assigné pour générer le numéro de demande"))
        
        if not self.creator.department.shortcut:
            raise ValidationError(_("Le département du créateur doit avoir un raccourci pour générer le numéro de demande"))
        
        year = timezone.now().year
        dept_shortcut = self.creator.department.shortcut.upper()
        prefix = f'DP-{dept_shortcut}-{year}'
        
        # Count existing requests for this department and year
        count = PaymentRequest.objects.filter(
            request_number__startswith=prefix
        ).exclude(request_number__isnull=True).exclude(request_number='').count() + 1
        
        return f'{prefix}-{count:04d}'

    def get_total_amount(self):
        """Calculate total amount from invoice attachments"""
        return self.attachments.filter(is_invoice=True).aggregate(
            total=Sum('total')
        )['total'] or Decimal('0')

    def validate_invoices(self):
        """Validate that at least one invoice attachment exists"""
        invoice_count = self.attachments.filter(is_invoice=True).count()
        if invoice_count == 0:
            raise ValidationError(
                _("Au moins une facture est requise pour la demande de paiement")
            )
        return True

    def check_required_documents(self):
        """Check if all required documents for payment requests are attached"""
        from apps.products.models import DocumentType
        
        # Get all document types that are required for payment requests
        required_doc_types = DocumentType.objects.filter(
            is_required_in_paiement_request=True
        )
        
        if not required_doc_types.exists():
            # No required documents configured, so validation passes
            return True
        
        # Get attached document type IDs
        attached_doc_type_ids = set(
            self.attachments.filter(document_type__isnull=False)
            .values_list('document_type_id', flat=True)
        )
        
        # Check if all required document types are attached
        required_doc_type_ids = set(required_doc_types.values_list('id', flat=True))
        missing_doc_types = required_doc_type_ids - attached_doc_type_ids
        
        if missing_doc_types:
            missing_names = list(
                DocumentType.objects.filter(id__in=missing_doc_types)
                .values_list('name', flat=True)
            )
            raise ValidationError(
                _("Les documents suivants sont requis mais manquants: %(documents)s") % {
                    'documents': ', '.join(missing_names)
                }
            )
        
        return True

    def can_edit(self, user):
        """Check if user can edit this request"""
        if user.has_perm('purchase.can_force_edit_payment_request'):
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

    # =============== FSM Transitions ===============
    
    @transition(field=status, source='draft', target='in_approval')
    def submit_for_approval(self, user):
        """Submit request for approval workflow"""
        from django.utils import timezone
        
        # Validate that at least one invoice exists
        self.validate_invoices()
        
        # Validate that all required documents are attached
        self.check_required_documents()
        
        if not self.workflow:
            self.workflow = WorkflowTemplate.objects.filter(
                document_type='payment_request',
                active=True
            ).first()
            
            if not self.workflow:
                raise ValidationError(
                    _("Aucun workflow actif trouvé pour les demandes de paiement")
                )
        
        # Note: request_number will be generated after the first approval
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


class PaymentRequestAttachment(models.Model):
    """Document attachments for payment requests"""
    payment_request = models.ForeignKey(
        PaymentRequest, 
        on_delete=models.CASCADE, 
        related_name='attachments'
    )
    document_type = models.ForeignKey(
        DocumentType,
        on_delete=models.PROTECT,
        related_name='payment_request_attachments',
        verbose_name=_("Type de document"),
        null=True,
        blank=True
    )
    label = models.CharField(
        max_length=255,
        verbose_name=_("Libellé"),
        help_text=_("Libellé personnalisé (si le type de document n'est pas sélectionné)")
    )
    is_invoice = models.BooleanField(
        default=False,
        verbose_name=_("Est une facture")
    )
    file = models.FileField(
        upload_to='payment_requests/%Y/%m/', 
        verbose_name=_("Fichier")
    )
    filename = models.CharField(max_length=255)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.PROTECT,
        related_name='uploaded_payment_attachments'
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)
    
    # Invoice-specific fields (only used if is_invoice=True)
    invoice_number = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_("Numéro de facture")
    )
    invoice_date = models.DateField(
        blank=True,
        null=True,
        verbose_name=_("Date de facture")
    )
    total = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name=_("Total")
    )
    object = models.TextField(
        blank=True,
        null=True,
        verbose_name=_("Objet")
    )

    class Meta:
        verbose_name = _("Pièce jointe")
        verbose_name_plural = _("Pièces jointes")
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.payment_request} - {self.label}"

    def clean(self):
        """Validate that invoice fields are provided when is_invoice=True"""
        # If document_type is set and it's marked as invoice, set is_invoice
        if self.document_type and self.document_type.is_invoice:
            self.is_invoice = True
        
        if self.is_invoice:
            if not self.invoice_number:
                raise ValidationError({
                    'invoice_number': _("Le numéro de facture est requis pour les factures")
                })
            if not self.invoice_date:
                raise ValidationError({
                    'invoice_date': _("La date de facture est requise pour les factures")
                })
            if not self.total:
                raise ValidationError({
                    'total': _("Le total est requis pour les factures")
                })
        
        # If document_type is set, use its name as label if label is empty
        if self.document_type and not self.label:
            self.label = self.document_type.name

    def save(self, *args, **kwargs):
        if not self.filename:
            self.filename = self.file.name if self.file else ''
        self.full_clean()
        super().save(*args, **kwargs)