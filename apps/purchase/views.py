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
        
        # Get all approval instances for purchase requests that are not complete/rejected
        approval_instances = ApprovalInstance.objects.filter(
            content_type=purchase_request_ct,
            is_complete=False,
            is_rejected=False
        ).select_related('workflow', 'content_type')
        
        # Filter to instances where current user is the pending approver
        pending_request_ids = []
        for instance in approval_instances:
            current_step = instance.get_current_step()
            if current_step and current_step.approver == user:
                pending_request_ids.append(instance.object_id)
        
        # Get the purchase requests
        queryset = PurchaseRequest.objects.filter(id__in=pending_request_ids)
        
        # Apply department filter for non-staff users and non-DAA users
        if not user.is_staff and not getattr(user, 'is_direction_des_achat', False) and user.department:
            queryset = queryset.filter(department=user.department)
        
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
        from apps.workflow.models import ApprovalInstance, ApprovalHistory
        from django.contrib.contenttypes.models import ContentType
        
        user = request.user
        purchase_request_ct = ContentType.objects.get_for_model(PurchaseRequest)
        
        # Get approval instances where user has approved or rejected at least one step
        user_history = ApprovalHistory.objects.filter(
            approver=user,
            action__in=['approved', 'rejected']
        ).values_list('approval_instance_id', flat=True).distinct()
        
        approval_instances = ApprovalInstance.objects.filter(
            id__in=user_history,
            content_type=purchase_request_ct
        ).select_related('workflow', 'content_type')
        
        # Get the purchase request IDs
        request_ids = approval_instances.values_list('object_id', flat=True).distinct()
        
        # Get the purchase requests
        queryset = PurchaseRequest.objects.filter(id__in=request_ids)
        
        # Apply department filter for non-staff users and non-DAA users
        if not user.is_staff and not getattr(user, 'is_direction_des_achat', False) and user.department:
            queryset = queryset.filter(department=user.department)
        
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
        queryset = PurchaseOrder.objects.all()
        
        # Filter by department - users only see their department's orders (unless staff)
        user = self.request.user
        if not user.is_staff:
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
        
        # Get all approval instances for purchase orders that are not complete/rejected
        approval_instances = ApprovalInstance.objects.filter(
            content_type=purchase_order_ct,
            is_complete=False,
            is_rejected=False
        ).select_related('workflow', 'content_type')
        
        # Filter to instances where current user is the pending approver
        pending_order_ids = []
        for instance in approval_instances:
            current_step = instance.get_current_step()
            if current_step and current_step.approver == user:
                pending_order_ids.append(instance.object_id)
        
        # Get the purchase orders
        queryset = PurchaseOrder.objects.filter(id__in=pending_order_ids)
        
        # Apply department filter for non-staff users and non-DAA users
        if not user.is_staff and not getattr(user, 'is_direction_des_achat', False) and user.department:
            queryset = queryset.filter(department=user.department)
        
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
        from apps.workflow.models import ApprovalInstance, ApprovalHistory
        from django.contrib.contenttypes.models import ContentType
        
        user = request.user
        purchase_order_ct = ContentType.objects.get_for_model(PurchaseOrder)
        
        # Get approval instances where user has approved or rejected at least one step
        user_history = ApprovalHistory.objects.filter(
            approver=user,
            action__in=['approved', 'rejected']
        ).values_list('approval_instance_id', flat=True).distinct()
        
        approval_instances = ApprovalInstance.objects.filter(
            id__in=user_history,
            content_type=purchase_order_ct
        ).select_related('workflow', 'content_type')
        
        # Get the purchase order IDs from approval instances
        order_ids_from_approvals = approval_instances.values_list('object_id', flat=True).distinct()
        
        # Get orders from approval history (includes approved, in_approval, and rejected)
        queryset = PurchaseOrder.objects.filter(id__in=order_ids_from_approvals)
        
        # Apply department filter for non-staff users and non-DAA users
        if not user.is_staff and not getattr(user, 'is_direction_des_achat', False) and user.department:
            queryset = queryset.filter(department=user.department)
        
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
        queryset = OrderAttachment.objects.all()
        if is_expanded(self.request, 'order'):
            queryset = queryset.select_related('order') 

        if is_expanded(self.request, 'document_type'):
            queryset = queryset.select_related('document_type') 

        if is_expanded(self.request, 'uploaded_by'):
            queryset = queryset.select_related('uploaded_by') 


        return queryset

