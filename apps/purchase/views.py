"""
Auto-generated views for purchase app
Generated on: 2025-11-02 11:13:25
"""

from .serializers import * 
from .models import * 
from .filters import * 
from rest_framework.permissions import IsAuthenticated
from rest_framework import viewsets, status
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_flex_fields import is_expanded



class PurchaseRequestViewSet(viewsets.ModelViewSet):
    """
    API endpoint for PurchaseRequest model
    """
    queryset = PurchaseRequest.objects.all()
    serializer_class = PurchaseRequestSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = PurchaseRequestFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


    def get_queryset(self):
        queryset = PurchaseRequest.objects.all()
        
        # Filter by department - users only see their department's requests
        # unless they are staff or have is_direction_des_achat flag
        user = self.request.user
        if not user.is_staff and not getattr(user, 'is_direction_des_achat', False):
            # Check if user has a department assigned
            if user.department:
                queryset = queryset.filter(department=user.department)
            else:
                # If user has no department, show nothing
                queryset = queryset.none()
        
        if is_expanded(self.request, 'creator'):
            queryset = queryset.select_related('creator') 

        if is_expanded(self.request, 'department'):
            queryset = queryset.select_related('department') 

        if is_expanded(self.request, 'workflow'):
            queryset = queryset.select_related('workflow') 


        return queryset
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def pending_for_me(self, request):
        """Get purchase requests pending for current user's approval"""
        from apps.workflow.models import ApprovalInstance, ApprovalHistory
        from django.contrib.contenttypes.models import ContentType
        
        user = request.user
        purchase_request_ct = ContentType.objects.get_for_model(PurchaseRequest)
        
        # Use ApprovalHistory records directly - these are what trigger notifications
        # If there's a pending ApprovalHistory for this user and the instance is not complete/rejected,
        # the user has a pending approval regardless of workflow state changes
        pending_request_ids = ApprovalHistory.objects.filter(
            approval_instance__content_type=purchase_request_ct,
            approval_instance__is_complete=False,
            approval_instance__is_rejected=False,
            action='pending',
            approver=user
        ).values_list('approval_instance__object_id', flat=True).distinct()
        
        # Get the purchase requests
        queryset = PurchaseRequest.objects.filter(id__in=pending_request_ids) if pending_request_ids else PurchaseRequest.objects.none()
        
        # Note: We don't apply department filter here because if a user is an approver,
        # they should see all requests pending their approval regardless of department.
        # The workflow step approver assignment already ensures proper access control.
        
        # Apply expansions
        if is_expanded(request, 'creator'):
            queryset = queryset.select_related('creator')
        if is_expanded(request, 'department'):
            queryset = queryset.select_related('department')
        if is_expanded(request, 'workflow'):
            queryset = queryset.select_related('workflow')
        
        # Apply filterset if provided
        filterset = self.filterset_class(request.query_params, queryset=queryset, request=request)
        queryset = filterset.qs if filterset else queryset
        
        # Apply pagination
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def approved_by_me_but_pending(self, request):
        """Get purchase requests that user has approved or rejected (approval history)"""
        from apps.workflow.models import ApprovalHistory
        from django.contrib.contenttypes.models import ContentType
        
        user = request.user
        purchase_request_ct = ContentType.objects.get_for_model(PurchaseRequest)
        
        # Get all purchase request IDs where user has approved or rejected at least one step
        # This shows ALL requests the user has acted on, regardless of final status:
        # - Fully approved requests (status='approved')
        # - Requests still in approval (status='in_approval')
        # - Rejected requests (status='rejected')
        request_ids = ApprovalHistory.objects.filter(
            approval_instance__content_type=purchase_request_ct,
            approver=user,
            action__in=['approved', 'rejected']
        ).values_list('approval_instance__object_id', flat=True).distinct()
        
        # Get all purchase requests where user has approval history
        # No status filter - show all requests user has acted on
        queryset = PurchaseRequest.objects.filter(id__in=request_ids)
        
        # Note: We don't apply department filter here because if a user has approved/rejected
        # a request, they should be able to see it in their history regardless of department.
        
        # Apply expansions
        if is_expanded(request, 'creator'):
            queryset = queryset.select_related('creator')
        if is_expanded(request, 'department'):
            queryset = queryset.select_related('department')
        if is_expanded(request, 'workflow'):
            queryset = queryset.select_related('workflow')
        
        # Apply filterset if provided
        filterset = self.filterset_class(request.query_params, queryset=queryset, request=request)
        queryset = filterset.qs if filterset else queryset
        
        # Apply pagination
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def submit_for_approval(self, request, pk=None):
        """Submit purchase request for approval"""
        purchase_request = self.get_object()
        
        try:
            purchase_request.submit_for_approval(request.user)
            purchase_request.save()
            return Response({
                'message': 'Demande d\'achat soumise pour approbation',
                'status': 'success'
            })
        except Exception as e:
            return Response({
                'error': str(e),
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def approval_status(self, request, pk=None):
        """Get approval status and history"""
        purchase_request = self.get_object()
        approval_instance = purchase_request.get_approval_instance()
        
        if not approval_instance:
            return Response({
                'status': purchase_request.status,
                'approval_instance': None,
                'can_approve': False
            })
        
        current_step = approval_instance.get_current_step()
        can_approve = current_step and current_step.approver == request.user
        
        from apps.workflow.serializers import ApprovalInstanceSerializer
        approval_serializer = ApprovalInstanceSerializer(approval_instance)
        
        return Response({
            'status': purchase_request.status,
            'approval_instance': approval_serializer.data,
            'current_step': {
                'id': current_step.id if current_step else None,
                'name': current_step.name if current_step else None,
                'approver': current_step.approver.id if current_step else None,
            },
            'can_approve': can_approve and not approval_instance.is_complete and not approval_instance.is_rejected
        })



class PurchaseRequestLineViewSet(viewsets.ModelViewSet):
    """
    API endpoint for PurchaseRequestLine model
    """
    queryset = PurchaseRequestLine.objects.all()
    serializer_class = PurchaseRequestLineSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = PurchaseRequestLineFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


    def get_queryset(self):
        queryset = PurchaseRequestLine.objects.all()
        if is_expanded(self.request, 'request'):
            queryset = queryset.select_related('request') 



        return queryset



class RequestAttachmentViewSet(viewsets.ModelViewSet):
    """
    API endpoint for RequestAttachment model
    """
    queryset = RequestAttachment.objects.all()
    serializer_class = RequestAttachmentSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = RequestAttachmentFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


    def get_queryset(self):
        queryset = RequestAttachment.objects.all()
        if is_expanded(self.request, 'request'):
            queryset = queryset.select_related('request') 

        if is_expanded(self.request, 'document_type'):
            queryset = queryset.select_related('document_type') 

        if is_expanded(self.request, 'uploaded_by'):
            queryset = queryset.select_related('uploaded_by') 


        return queryset



class PurchaseOrderViewSet(viewsets.ModelViewSet):
    """
    API endpoint for PurchaseOrder model
    """
    queryset = PurchaseOrder.objects.all()
    serializer_class = PurchaseOrderSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = PurchaseOrderFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


    def get_queryset(self):
        from apps.workflow.models import ApprovalInstance, ApprovalHistory
        from django.contrib.contenttypes.models import ContentType
        from django.db.models import Q
        
        queryset = PurchaseOrder.objects.all()
        
        # Filter by department - users only see their department's orders (unless staff)
        # However, approvers should also see orders they need to approve, regardless of department
        user = self.request.user
        if not user.is_staff:
            purchase_order_ct = ContentType.objects.get_for_model(PurchaseOrder)
            
            # Get order IDs where user is an approver (pending or has approval history)
            approver_order_ids = list(ApprovalHistory.objects.filter(
                approval_instance__content_type=purchase_order_ct,
                approver=user
            ).values_list('approval_instance__object_id', flat=True).distinct())
            
            # Build query: order in user's department OR order is being approved by user
            if user.department:
                if approver_order_ids:
                    queryset = queryset.filter(
                        Q(department=user.department) |
                        Q(id__in=approver_order_ids)
                    )
                else:
                    # No orders to approve, only show department orders
                    queryset = queryset.filter(department=user.department)
            else:
                # If user has no department, only show orders they're approving
                if approver_order_ids:
                    queryset = queryset.filter(id__in=approver_order_ids)
                else:
                    # No department and no orders to approve, show nothing
                    queryset = queryset.none()
        
        if is_expanded(self.request, 'creator'):
            queryset = queryset.select_related('creator') 

        if is_expanded(self.request, 'department'):
            queryset = queryset.select_related('department') 

        if is_expanded(self.request, 'supplier'):
            queryset = queryset.select_related('supplier') 

        if is_expanded(self.request, 'purchase_request'):
            queryset = queryset.select_related('purchase_request') 

        if is_expanded(self.request, 'workflow'):
            queryset = queryset.select_related('workflow') 


        return queryset
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def submit_for_approval(self, request, pk=None):
        """Submit purchase order for approval"""
        order = self.get_object()
        
        try:
            order.submit_for_approval(request.user)
            order.save()
            return Response({
                'message': 'Bon de commande soumis pour approbation',
                'status': 'success'
            })
        except Exception as e:
            return Response({
                'error': str(e),
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def return_to_draft(self, request, pk=None):
        """Return purchase order to draft"""
        order = self.get_object()
        
        try:
            order.return_to_draft(request.user)
            order.save()
            return Response({
                'message': 'Bon de commande retourné en brouillon',
                'status': 'success'
            })
        except Exception as e:
            return Response({
                'error': str(e),
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def category_violations(self, request, pk=None):
        """Get category limit violations for this purchase order"""
        order = self.get_object()
        violations = order.validate_category_limits()
        
        # Serialize violations for API response
        violations_data = {}
        for cat_id, violation in violations.items():
            violations_data[cat_id] = {
                'category': {
                    'id': violation['category'].id,
                    'name': violation['category'].name,
                    'reference': violation['category'].reference,
                },
                'exceeded': violation['exceeded'],
                'current_amount': float(violation['current_amount']),
                'historical_amount': float(violation['historical_amount']),
                'total_amount': float(violation['total_amount']),
                'limit': float(violation['limit']),
                'warning_message': violation['warning_message'],
                'required_documents': [
                    {
                        'id': cat_doc.document_type.id,
                        'name': cat_doc.document_type.name,
                        'code': cat_doc.document_type.code,
                    }
                    for cat_doc in violation['required_documents']
                ],
            }
        
        # Check which required documents are attached
        attached_doc_types = set(
            order.attachments.values_list('document_type_id', flat=True)
        )
        
        # Mark which required documents are missing
        missing_documents = []
        for cat_id, violation_data in violations_data.items():
            for doc in violation_data['required_documents']:
                if doc['id'] not in attached_doc_types:
                    missing_documents.append({
                        'category_id': int(cat_id),
                        'category_name': violation_data['category']['name'],
                        'document': doc,
                    })
        
        return Response({
            'violations': violations_data,
            'has_violations': bool(violations),
            'missing_documents': missing_documents,
            'all_documents_attached': order.check_required_documents() if violations else True,
        })
    
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def approval_status(self, request, pk=None):
        """Get approval status and history"""
        order = self.get_object()
        approval_instance = order.get_approval_instance()
        
        if not approval_instance:
            return Response({
                'status': order.status,
                'approval_instance': None,
                'can_approve': False
            })
        
        current_step = approval_instance.get_current_step()
        can_approve = current_step and current_step.approver == request.user
        
        from apps.workflow.serializers import ApprovalInstanceSerializer
        approval_serializer = ApprovalInstanceSerializer(approval_instance)
        
        return Response({
            'status': order.status,
            'approval_instance': approval_serializer.data,
            'current_step': {
                'id': current_step.id if current_step else None,
                'name': current_step.name if current_step else None,
                'approver': current_step.approver.id if current_step else None,
            },
            'can_approve': can_approve and not approval_instance.is_complete and not approval_instance.is_rejected
        })
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def pending_for_me(self, request):
        """Get purchase orders pending for current user's approval"""
        from apps.workflow.models import ApprovalInstance, ApprovalHistory
        from django.contrib.contenttypes.models import ContentType
        
        user = request.user
        purchase_order_ct = ContentType.objects.get_for_model(PurchaseOrder)
        
        # Use ApprovalHistory records directly - these are what trigger notifications
        # If there's a pending ApprovalHistory for this user and the instance is not complete/rejected,
        # the user has a pending approval regardless of workflow state changes
        pending_order_ids = ApprovalHistory.objects.filter(
            approval_instance__content_type=purchase_order_ct,
            approval_instance__is_complete=False,
            approval_instance__is_rejected=False,
            action='pending',
            approver=user
        ).values_list('approval_instance__object_id', flat=True).distinct()
        
        # Get the purchase orders
        queryset = PurchaseOrder.objects.filter(id__in=pending_order_ids) if pending_order_ids else PurchaseOrder.objects.none()
        
        # Note: We don't apply department filter here because if a user is an approver,
        # they should see all orders pending their approval regardless of department.
        # The workflow step approver assignment already ensures proper access control.
        
        # Apply expansions
        if is_expanded(request, 'creator'):
            queryset = queryset.select_related('creator')
        if is_expanded(request, 'department'):
            queryset = queryset.select_related('department')
        if is_expanded(request, 'supplier'):
            queryset = queryset.select_related('supplier')
        if is_expanded(request, 'workflow'):
            queryset = queryset.select_related('workflow')
        
        # Apply filterset if provided
        filterset = self.filterset_class(request.query_params, queryset=queryset, request=request)
        queryset = filterset.qs if filterset else queryset
        
        # Apply pagination
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def approved_by_me_but_pending(self, request):
        """Get purchase orders that user has approved or rejected (approval history)"""
        from apps.workflow.models import ApprovalHistory
        from django.contrib.contenttypes.models import ContentType
        
        user = request.user
        purchase_order_ct = ContentType.objects.get_for_model(PurchaseOrder)
        
        # Get all purchase order IDs where user has approved or rejected at least one step
        # This shows ALL orders the user has acted on, regardless of final status:
        # - Fully approved orders (status='approved')
        # - Orders still in approval (status='in_approval')
        # - Rejected orders (status='rejected')
        order_ids = ApprovalHistory.objects.filter(
            approval_instance__content_type=purchase_order_ct,
            approver=user,
            action__in=['approved', 'rejected']
        ).values_list('approval_instance__object_id', flat=True).distinct()
        
        # Get all purchase orders where user has approval history
        # No status filter - show all orders user has acted on
        queryset = PurchaseOrder.objects.filter(id__in=order_ids)
        
        # Note: We don't apply department filter here because if a user has approved/rejected
        # an order, they should be able to see it in their history regardless of department.
        
        # Apply expansions
        if is_expanded(request, 'creator'):
            queryset = queryset.select_related('creator')
        if is_expanded(request, 'department'):
            queryset = queryset.select_related('department')
        if is_expanded(request, 'supplier'):
            queryset = queryset.select_related('supplier')
        if is_expanded(request, 'workflow'):
            queryset = queryset.select_related('workflow')
        
        # Apply filterset if provided
        filterset = self.filterset_class(request.query_params, queryset=queryset, request=request)
        queryset = filterset.qs if filterset else queryset
        
        # Apply pagination
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)



class PurchaseOrderLineViewSet(viewsets.ModelViewSet):
    """
    API endpoint for PurchaseOrderLine model
    """
    queryset = PurchaseOrderLine.objects.all()
    serializer_class = PurchaseOrderLineSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = PurchaseOrderLineFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


    def get_queryset(self):
        queryset = PurchaseOrderLine.objects.all()
        if is_expanded(self.request, 'order'):
            queryset = queryset.select_related('order') 



        return queryset



class OrderAttachmentViewSet(viewsets.ModelViewSet):
    """
    API endpoint for OrderAttachment model
    Allows approvers to view attachments for orders they're approving
    """
    queryset = OrderAttachment.objects.all()
    serializer_class = OrderAttachmentSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = OrderAttachmentFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


    def get_queryset(self):
        from apps.workflow.models import ApprovalInstance, ApprovalHistory
        from django.contrib.contenttypes.models import ContentType
        from django.db.models import Q
        
        user = self.request.user
        queryset = OrderAttachment.objects.all()
        
        # Allow staff to see all attachments
        if user.is_staff:
            pass
        else:
            # For non-staff users, allow access if:
            # 1. The attachment's order belongs to their department, OR
            # 2. They are an approver for the order (pending or approved by them)
            purchase_order_ct = ContentType.objects.get_for_model(PurchaseOrder)
            
            # Get order IDs where user is an approver (pending or approved)
            approver_order_ids = ApprovalHistory.objects.filter(
                approval_instance__content_type=purchase_order_ct,
                approval_instance__is_complete=False,
                approval_instance__is_rejected=False,
                approver=user
            ).values_list('approval_instance__object_id', flat=True).distinct()
            
            # Build query: order in user's department OR order is being approved by user
            if user.department:
                queryset = queryset.filter(
                    Q(order__department=user.department) |
                    Q(order__id__in=approver_order_ids)
                )
            else:
                # If user has no department, only show orders they're approving
                queryset = queryset.filter(order__id__in=approver_order_ids)
        
        if is_expanded(self.request, 'order'):
            queryset = queryset.select_related('order') 

        if is_expanded(self.request, 'document_type'):
            queryset = queryset.select_related('document_type') 

        if is_expanded(self.request, 'uploaded_by'):
            queryset = queryset.select_related('uploaded_by') 


        return queryset

