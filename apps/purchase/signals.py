from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from .models import PurchaseRequest, PurchaseOrder


@receiver(pre_save, sender=PurchaseRequest)
def track_request_status_changes(sender, instance, **kwargs):
    """Track status changes for notification purposes"""
    if instance.pk:
        try:
            old_instance = PurchaseRequest.objects.get(pk=instance.pk)
            if old_instance.status != instance.status:
                instance._status_changed = {
                    'old': old_instance.status,
                    'new': instance.status
                }
        except PurchaseRequest.DoesNotExist:
            pass


@receiver(post_save, sender=PurchaseRequest)
def audit_purchase_request_changes(sender, instance, created, **kwargs):
    """Log all purchase request changes for audit trail"""
    if created:
        print(f"[AUDIT] Purchase Request created: "
              f"{instance.reference or 'DRAFT'} by {instance.creator}")
    else:
        print(f"[AUDIT] Purchase Request updated: "
              f"{instance.reference or 'DRAFT'}")


@receiver(pre_save, sender=PurchaseOrder)
def track_order_status_changes(sender, instance, **kwargs):
    """Track status changes for notification purposes"""
    if instance.pk:
        try:
            old_instance = PurchaseOrder.objects.get(pk=instance.pk)
            if old_instance.status != instance.status:
                instance._status_changed = {
                    'old': old_instance.status,
                    'new': instance.status
                }
        except PurchaseOrder.DoesNotExist:
            pass


@receiver(post_save, sender=PurchaseOrder)
def audit_purchase_order_changes(sender, instance, created, **kwargs):
    """Log all purchase order changes for audit trail"""
    if created:
        print(f"[AUDIT] Purchase Order created: "
              f"{instance.reference or 'DRAFT'} by {instance.creator}")
    else:
        print(f"[AUDIT] Purchase Order updated: "
              f"{instance.order_number or instance.reference or 'DRAFT'}")
