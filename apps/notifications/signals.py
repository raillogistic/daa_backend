from django.db.models.signals import post_save
from django.dispatch import receiver, Signal
from .services import PurchaseNotificationService
import threading


# Custom signals for workflow
approval_step_activated = Signal()  # args: instance, step, approver
approval_completed = Signal()  # args: instance, document
approval_rejected = Signal()  # args: instance, document, approver, reason


def _handle_approval_step_activated_sync(sender, instance, step, approver, **kwargs):
    """Synchronous handler for approval step activation"""
    document = instance.content_object
    PurchaseNotificationService.notify_approval_request(document, step, approver)


@receiver(approval_step_activated)
def handle_approval_step_activated(sender, instance, step, approver, **kwargs):
    """Handle approval step activation (asynchronously)"""
    # Run in background thread to avoid blocking
    thread = threading.Thread(
        target=_handle_approval_step_activated_sync,
        args=(sender, instance, step, approver),
        kwargs=kwargs,
        daemon=True
    )
    thread.start()


def _handle_approval_completed_sync(sender, instance, document, **kwargs):
    """Synchronous handler for approval completion"""
    PurchaseNotificationService.notify_approval_complete(document, instance)


@receiver(approval_completed)
def handle_approval_completed(sender, instance, document, **kwargs):
    """Handle approval completion (asynchronously)"""
    # Run in background thread to avoid blocking
    thread = threading.Thread(
        target=_handle_approval_completed_sync,
        args=(sender, instance, document),
        kwargs=kwargs,
        daemon=True
    )
    thread.start()


def _handle_approval_rejected_sync(sender, instance, document, approver, reason, **kwargs):
    """Synchronous handler for approval rejection"""
    PurchaseNotificationService.notify_rejection(document, approver, reason)


@receiver(approval_rejected)
def handle_approval_rejected(sender, instance, document, approver, reason, **kwargs):
    """Handle approval rejection (asynchronously)"""
    # Run in background thread to avoid blocking
    thread = threading.Thread(
        target=_handle_approval_rejected_sync,
        args=(sender, instance, document, approver, reason),
        kwargs=kwargs,
        daemon=True
    )
    thread.start()


def connect_purchase_signals():
    """Connect to purchase app signals"""
    try:
        from apps.purchase.models import PurchaseRequest, PurchaseOrder, PaymentRequest
        from django.db.models.signals import pre_save, post_save
        
        # Track status changes for Purchase Requests
        @receiver(pre_save, sender=PurchaseRequest)
        def track_request_status(sender, instance, **kwargs):
            if instance.pk:
                try:
                    old = PurchaseRequest.objects.get(pk=instance.pk)
                    if old.status != instance.status:
                        instance._old_status = old.status
                except PurchaseRequest.DoesNotExist:
                    pass
        
        @receiver(post_save, sender=PurchaseRequest)
        def notify_request_status_change(sender, instance, created, **kwargs):
            if not created and hasattr(instance, '_old_status'):
                PurchaseNotificationService.notify_status_change(
                    instance,
                    instance._old_status,
                    instance.status
                )
        
        # Track status changes for Purchase Orders
        @receiver(pre_save, sender=PurchaseOrder)
        def track_order_status(sender, instance, **kwargs):
            if instance.pk:
                try:
                    old = PurchaseOrder.objects.get(pk=instance.pk)
                    if old.status != instance.status:
                        instance._old_status = old.status
                except PurchaseOrder.DoesNotExist:
                    pass
        
        @receiver(post_save, sender=PurchaseOrder)
        def notify_order_status_change(sender, instance, created, **kwargs):
            if not created and hasattr(instance, '_old_status'):
                PurchaseNotificationService.notify_status_change(
                    instance,
                    instance._old_status,
                    instance.status
                )
        
        # Track status changes for Payment Requests
        @receiver(pre_save, sender=PaymentRequest)
        def track_payment_request_status(sender, instance, **kwargs):
            if instance.pk:
                try:
                    old = PaymentRequest.objects.get(pk=instance.pk)
                    if old.status != instance.status:
                        instance._old_status = old.status
                except PaymentRequest.DoesNotExist:
                    pass
        
        @receiver(post_save, sender=PaymentRequest)
        def notify_payment_request_status_change(sender, instance, created, **kwargs):
            if not created and hasattr(instance, '_old_status'):
                PurchaseNotificationService.notify_status_change(
                    instance,
                    instance._old_status,
                    instance.status
                )
    
    except ImportError:
        pass  # Purchase app not installed yet
