"""
Auto-generated filters for purchase app
Generated on: 2025-11-02 11:13:25
"""

from .models import *
from .serializers import *
from src.utils import generate_filter_set

PurchaseRequestFilter = generate_filter_set(PurchaseRequest)
PurchaseRequestLineFilter = generate_filter_set(PurchaseRequestLine)
RequestAttachmentFilter = generate_filter_set(RequestAttachment)
PurchaseOrderFilter = generate_filter_set(PurchaseOrder)
PurchaseOrderLineFilter = generate_filter_set(PurchaseOrderLine)
OrderAttachmentFilter = generate_filter_set(OrderAttachment)
DeliveryConfirmationFilter = generate_filter_set(DeliveryConfirmation)
DeliveryNoteFilter = generate_filter_set(DeliveryNote)
PaymentRequestFilter = generate_filter_set(PaymentRequest)
PaymentRequestAttachmentFilter = generate_filter_set(PaymentRequestAttachment)
