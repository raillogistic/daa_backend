from django.db import models
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as _
from apps.notifications.signals import (
    approval_step_activated,
    approval_completed,
    approval_rejected
)

User = get_user_model()


class WorkflowTemplate(models.Model):
    """Workflow template configuration"""
    DOCUMENT_TYPE_CHOICES = [
        ('purchase_request', _('Demande d\'Achat')),
        ('purchase_order', _('Bon de Commande')),
        ('payment_request', _('Demande de Paiement')),
    ]
    
    name = models.CharField(max_length=200, verbose_name=_("Nom du workflow"))
    document_type = models.CharField(
        max_length=50, 
        choices=DOCUMENT_TYPE_CHOICES,
        verbose_name=_("Type de document")
    )
    active = models.BooleanField(default=True, verbose_name=_("Actif"))
    description = models.TextField(blank=True, null=True)
    is_deleted = models.BooleanField(default=False, verbose_name=_("Supprimé"))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Modèle de workflow")
        verbose_name_plural = _("Modèles de workflow")
        ordering = ['document_type', 'name']

    def __str__(self):
        return f"{self.name} ({self.get_document_type_display()})"

    @transaction.atomic
    def save(self, *args, **kwargs):
        """
        Override save to ensure only one workflow is active per document type.
        When a workflow is set as active, all other workflows with the same
        document_type are automatically set to inactive.
        """
        # If this workflow is being set to active, deactivate all others
        if self.active and not self.is_deleted:
            # Create a filter for other workflows with the same document_type
            filter_kwargs = {
                'document_type': self.document_type,
                'active': True,
                'is_deleted': False
            }
            
            # Exclude this instance if it exists (has pk)
            queryset = WorkflowTemplate.objects.filter(**filter_kwargs)
            if self.pk:
                queryset = queryset.exclude(pk=self.pk)
            
            # Deactivate all other active workflows with the same document_type
            queryset.update(active=False)
        
        super().save(*args, **kwargs)

    def get_ordered_steps(self, document=None):
        """
        Get workflow steps in order, optionally filtered by document amount_limit.
        If document is provided, only returns steps that apply to the document.
        """
        steps = self.steps.filter(active=True, is_deleted=False).order_by('sequence')
        
        if document is not None:
            # Filter steps that apply to this document based on amount_limit
            applicable_steps = []
            for step in steps:
                if step.applies_to_document(document):
                    applicable_steps.append(step)
            return applicable_steps
        
        return steps

    def get_step_count(self):
        """Get number of active steps"""
        return self.steps.filter(active=True, is_deleted=False).count()

    def validate_step_sequences(self):
        """Validate that step sequences are continuous"""
        steps = list(self.get_ordered_steps().values_list('sequence', flat=True))
        expected = list(range(1, len(steps) + 1))
        return steps == expected
    
    def delete(self, hard=False, *args, **kwargs):
        """Soft delete by default, hard delete if hard=True"""
        if hard:
            super().delete(*args, **kwargs)
        else:
            self.is_deleted = True
            self.active = False  # Also deactivate when soft deleted
            self.save(update_fields=['is_deleted', 'active'])

class WorkflowStep(models.Model):
    """Individual workflow step configuration"""
    APPROVER_TYPE_CHOICES = [
        ('requester_department_manager', _('Responsable de direction demandeuse')),
        ('department_manager', _('Responsable de direction')),
        ('specific_user', _('Utilisateur spécifique')),
    ]
    
    workflow = models.ForeignKey(
        WorkflowTemplate, 
        on_delete=models.CASCADE, 
        related_name='steps'
    )
    name = models.CharField(max_length=200, verbose_name=_("Nom de l'étape"))
    sequence = models.IntegerField(verbose_name=_("Séquence"))
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.PROTECT,
        related_name='workflow_steps',
        verbose_name=_("Approbateur"),
        null=True,
        blank=True,
        help_text=_("Utilisateur spécifique (requis si approver_type est 'specific_user')")
    )
    approver_type = models.CharField(
        max_length=50,
        choices=APPROVER_TYPE_CHOICES,
        default='specific_user',
        verbose_name=_("Type d'approbateur")
    )
    department = models.ForeignKey(
        'core.Department',
        on_delete=models.PROTECT,
        related_name='workflow_steps',
        verbose_name=_("Département"),
        null=True,
        blank=True,
        help_text=_("Département (requis si approver_type est 'department_manager')")
    )
    required = models.BooleanField(default=True, verbose_name=_("Obligatoire"))
    send_email = models.BooleanField(default=True, verbose_name=_("Envoyer email"))
    send_notification = models.BooleanField(
        default=True, 
        verbose_name=_("Envoyer notification")
    )
    amount_limit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name=_("Montant minimum (DA)"),
        help_text=_("Montant minimum du bon de commande pour que cette étape soit requise. Laissez vide pour que l'étape soit toujours requise.")
    )
    active = models.BooleanField(default=True, verbose_name=_("Actif"))
    is_deleted = models.BooleanField(default=False, verbose_name=_("Supprimé"))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def get_approver_for_document(self, document):
        """
        Get the actual approver for a document based on approver_type.
        - 'requester_department_manager': returns the manager of the document creator's department
        - 'department_manager': returns the manager of the selected department
        - 'specific_user': returns the selected user
        
        Checks for active interims first, and if found, returns the acting manager instead.
        """
        from django.utils import timezone
        from datetime import date
        
        # Determine which department to check for interims
        department_to_check = None
        if self.approver_type == 'requester_department_manager':
            creator = getattr(document, 'creator', None)
            if creator:
                department_to_check = getattr(creator, 'department', None)
        elif self.approver_type == 'department_manager':
            department_to_check = self.department
        
        # Check for active interim if we have a department
        if department_to_check:
            today = timezone.now().date()
            active_interim = Interim.objects.filter(
                department=department_to_check,
                start_date__lte=today,
                end_date__gte=today,
                active=True
            ).first()
            
            if active_interim and active_interim.acting_user:
                return active_interim.acting_user
        
        # No active interim, return regular approver
        if self.approver_type == 'specific_user':
            return self.approver
        elif self.approver_type == 'requester_department_manager':
            # Get the creator's department manager
            creator = getattr(document, 'creator', None)
            if not creator:
                return None
            
            department = getattr(creator, 'department', None)
            if not department:
                return None
            
            return getattr(department, 'manager', None)
        elif self.approver_type == 'department_manager':
            # Get the manager of the selected department
            if not self.department:
                return None
            return getattr(self.department, 'manager', None)
        return None
    
    def clean(self):
        """Validate that required fields are set based on approver_type"""
        from django.core.exceptions import ValidationError
        
        if self.approver_type == 'specific_user' and not self.approver:
            raise ValidationError({
                'approver': _("L'approbateur est requis lorsque le type est 'Utilisateur spécifique'")
            })
        
        if self.approver_type == 'department_manager' and not self.department:
            raise ValidationError({
                'department': _("Le département est requis lorsque le type est 'Responsable de direction'")
            })
    
    def save(self, *args, **kwargs):
        """Override save to run validation"""
        self.full_clean()
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = _("Étape de workflow")
        verbose_name_plural = _("Étapes de workflow")
        ordering = ['workflow', 'sequence']
        unique_together = ['workflow', 'sequence']

    def __str__(self):
        return f"{self.workflow.name} - Step {self.sequence}: {self.name}"
    
    def applies_to_document(self, document):
        """
        Check if this step applies to the given document based on amount_limit.
        - If amount_limit is None: step always applies
        - If amount_limit is set: step only applies if document total >= amount_limit
        """
        if self.amount_limit is None:
            return True
        
        # Get document total amount
        if hasattr(document, 'get_total_amount'):
            document_total = document.get_total_amount()
            return document_total >= self.amount_limit
        
        # If document doesn't have get_total_amount, assume it applies
        return True
    
    def delete(self, hard=False, *args, **kwargs):
        """Soft delete by default, hard delete if hard=True"""
        if hard:
            super().delete(*args, **kwargs)
        else:
            self.is_deleted = True
            self.active = False  # Also deactivate when soft deleted
            self.save(update_fields=['is_deleted', 'active'])

class ApprovalInstance(models.Model):
    """Tracks approval progress for a document"""
    
    # Generic relationship to PurchaseRequest or PurchaseOrder
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey('content_type', 'object_id')
    
    workflow = models.ForeignKey(WorkflowTemplate, on_delete=models.PROTECT)
    current_step_sequence = models.IntegerField(default=0)
    is_complete = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("Instance d'approbation")
        verbose_name_plural = _("Instances d'approbation")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['content_type', 'object_id']),
        ]

    def __str__(self):
        return f"Approval {self.id} - Step {self.current_step_sequence}"

    def get_current_step(self):
        """Get current workflow step"""
        if self.current_step_sequence == 0:
            return None
        
        document = self.content_object
        applicable_steps = self.workflow.get_ordered_steps(document)
        
        # Find step with matching sequence in applicable steps
        for step in applicable_steps:
            if step.sequence == self.current_step_sequence:
                return step
        
        return None

    def get_next_step(self):
        """Get next workflow step, filtered by amount_limit"""
        document = self.content_object
        applicable_steps = self.workflow.get_ordered_steps(document)
        
        # Find next step after current sequence
        for step in applicable_steps:
            if step.sequence > self.current_step_sequence:
                return step
        
        return None

    def get_all_steps(self):
        """Get all workflow steps applicable to the document"""
        document = self.content_object
        return self.workflow.get_ordered_steps(document)

    def get_progress_percentage(self):
        """Calculate approval progress percentage"""
        document = self.content_object
        applicable_steps = self.workflow.get_ordered_steps(document)
        total_steps = len(applicable_steps)
        
        if total_steps == 0:
            return 0
        
        approved_steps = self.history.filter(action='approved').count()
        return int((approved_steps / total_steps) * 100)

    def get_all_approvers(self):
        """Get list of all approvers in workflow"""
        return User.objects.filter(
            workflow_steps__workflow=self.workflow,
            workflow_steps__active=True,
            workflow_steps__is_deleted=False
        ).distinct()

    def get_pending_approver(self):
        """Get current pending approver"""
        current_step = self.get_current_step()
        if not current_step:
            return None
        
        # Get approver based on approver_type
        document = self.content_object
        return current_step.get_approver_for_document(document) if document else current_step.approver

    @transaction.atomic
    def advance_to_next_step(self):
        """Move to next approval step"""
        next_step = self.get_next_step()
        
        if not next_step:
            self.is_complete = True
            from django.utils import timezone
            self.completed_at = timezone.now()
            self.save()
            
            # Emit completion signal
            approval_completed.send(
                sender=self.__class__,
                instance=self,
                document=self.content_object
            )
            
            self._approve_document()
            return None
        
        # Get the actual approver based on approver_type
        document = self.content_object
        actual_approver = next_step.get_approver_for_document(document) if document else next_step.approver
        
        if not actual_approver:
            raise ValidationError(
                _("Impossible de déterminer l'approbateur pour cette étape. "
                  "Vérifiez que l'approbateur est défini ou que le créateur a un département avec un manager.")
            )
        
        ApprovalHistory.objects.create(
            approval_instance=self,
            step=next_step,
            approver=actual_approver,
            action='pending',
        )
        
        self.current_step_sequence = next_step.sequence
        self.save()
        
        # Emit step activation signal
        approval_step_activated.send(
            sender=self.__class__,
            instance=self,
            step=next_step,
            approver=actual_approver
        )
        
        return next_step

    @transaction.atomic
    def approve_current_step(self, approver, notes=''):
        """Approve current step and advance"""
        current_step = self.get_current_step()
        
        if not current_step:
            raise ValidationError(_("Aucune étape en cours"))
        
        # Get the actual approver for this step
        document = self.content_object
        actual_approver = current_step.get_approver_for_document(document) if document else current_step.approver
        
        if actual_approver != approver:
            raise ValidationError(_("Vous n'êtes pas l'approbateur de cette étape"))
        
        history = ApprovalHistory.objects.filter(
            approval_instance=self,
            step=current_step,
            action='pending'
        ).first()
        
        if history:
            from django.utils import timezone
            history.action = 'approved'
            history.action_date = timezone.now()
            history.notes = notes
            history.save()
        
        # Generate request_number for purchase requests after first approval
        if document and hasattr(document, 'request_number'):
            # Check if this is the first approval (sequence 1) and request_number is not set
            if current_step.sequence == 1 and not document.request_number:
                if hasattr(document, '_generate_request_number'):
                    document.request_number = document._generate_request_number()
                    document.save(update_fields=['request_number'])
        
        self.advance_to_next_step()

        
    @transaction.atomic
    def reject_current_step(self, approver, reason):
        """Reject current step"""
        current_step = self.get_current_step()
        
        if not current_step:
            raise ValidationError(_("Aucune étape en cours"))
        
        # Get the actual approver for this step
        document = self.content_object
        actual_approver = current_step.get_approver_for_document(document) if document else current_step.approver
        
        if actual_approver != approver:
            raise ValidationError(_("Vous n'êtes pas l'approbateur de cette étape"))
        
        history = ApprovalHistory.objects.filter(
            approval_instance=self,
            step=current_step,
            action='pending'
        ).first()
        
        if history:
            from django.utils import timezone
            history.action = 'rejected'
            history.action_date = timezone.now()
            history.notes = reason
            history.save()
        
        self.is_rejected = True
        self.save()
        
        # Emit rejection signal
        approval_rejected.send(
            sender=self.__class__,
            instance=self,
            document=self.content_object,
            approver=approver,
            reason=reason
        )
        
        self._reject_document(approver, reason)

    def _approve_document(self):
        """Mark document as approved"""
        document = self.content_object
        
        if hasattr(document, 'mark_approved'):
            last_history = self.history.filter(
                action='approved'
            ).order_by('-action_date').first()
            approver = last_history.approver if last_history else None
            
            document.mark_approved(approver)
            document.save()
            
            # Notifications are handled by the approval_completed signal
            # which is sent in advance_to_next_step() when workflow completes

    def _reject_document(self, approver, reason):
        """Mark document as rejected"""
        document = self.content_object
        
        if hasattr(document, 'mark_rejected'):
            document.mark_rejected(approver, reason)
            document.save()
            
            # Notifications are handled by the approval_rejected signal
            # which is sent in reject_current_step()

    # def _send_step_notification(self, step):
    #     """Send notification for step activation"""
    #     from apps.workflow.notifications import send_approval_request_notification
    #     send_approval_request_notification(self, step)

    # def _send_completion_notification(self):
    #     """Send notification when approval is complete"""
    #     from apps.workflow.notifications import send_approval_complete_notification
    #     send_approval_complete_notification(self)

    # def _send_rejection_notification(self, approver, reason):
    #     """Send notification when document is rejected"""
    #     from apps.workflow.notifications import send_rejection_notification
    #     send_rejection_notification(self, approver, reason)

class ApprovalHistory(models.Model):
    """Audit log of approval actions"""
    ACTION_CHOICES = [
        ('pending', _('En attente')),
        ('approved', _('Approuvé')),
        ('rejected', _('Rejeté')),
    ]
    
    approval_instance = models.ForeignKey(
        ApprovalInstance,
        on_delete=models.CASCADE,
        related_name='history'
    )
    step = models.ForeignKey(WorkflowStep, on_delete=models.PROTECT)
    approver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    action_date = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Historique d'approbation")
        verbose_name_plural = _("Historiques d'approbation")
        ordering = ['approval_instance', 'step__sequence', '-created_at']

    def __str__(self):
        return f"{self.step.name} - {self.get_action_display()}"

class Interim(models.Model):
    """Interim management - temporary acting managers when regular managers are on leave"""
    department = models.ForeignKey(
        'core.Department',
        on_delete=models.CASCADE,
        related_name='interims',
        verbose_name=_("Département")
    )
    acting_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='acting_interims',
        verbose_name=_("Responsable intérimaire")
    )
    start_date = models.DateField(verbose_name=_("Date de début"))
    end_date = models.DateField(verbose_name=_("Date de fin"))
    active = models.BooleanField(default=True, verbose_name=_("Actif"))
    notes = models.TextField(blank=True, null=True, verbose_name=_("Notes"))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_interims',
        verbose_name=_("Créé par"),
        null=True,
        blank=True
    )

    class Meta:
        verbose_name = _("Intérim")
        verbose_name_plural = _("Intérims")
        ordering = ['-start_date', 'department']
        indexes = [
            models.Index(fields=['department', 'start_date', 'end_date']),
        ]

    def __str__(self):
        return f"{self.department.name} - {self.acting_user.get_full_name()} ({self.start_date} - {self.end_date})"
    
    def clean(self):
        """Validate interim dates"""
        from django.core.exceptions import ValidationError
        from django.utils import timezone
        
        if self.end_date < self.start_date:
            raise ValidationError({
                'end_date': _("La date de fin doit être postérieure à la date de début")
            })
        
        # Check for overlapping interims for the same department
        today = timezone.now().date()
        overlapping = Interim.objects.filter(
            department=self.department,
            active=True,
            start_date__lte=self.end_date,
            end_date__gte=self.start_date
        )
        
        if self.pk:
            overlapping = overlapping.exclude(pk=self.pk)
        
        if overlapping.exists():
            raise ValidationError({
                'start_date': _("Il existe déjà un intérim actif pour ce département sur cette période")
            })
    
    def save(self, *args, **kwargs):
        """Override save to run validation"""
        self.full_clean()
        super().save(*args, **kwargs)
    
    def is_active(self):
        """Check if interim is currently active based on dates"""
        from django.utils import timezone
        today = timezone.now().date()
        return self.active and self.start_date <= today <= self.end_date
