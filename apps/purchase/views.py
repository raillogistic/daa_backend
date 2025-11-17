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
from django.db import transaction
from django.utils import timezone
from decimal import Decimal
from django.template.loader import render_to_string, get_template
from django.http import HttpResponse
from io import BytesIO
from apps.core.models import CompanySettings
from src.utils import decimalToText, getCompanyLogoUrl
try:
    from weasyprint import HTML
    WEASYPRINT_AVAILABLE = True
except ImportError:
    WEASYPRINT_AVAILABLE = False
    HTML = None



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
        """Get approval status and history with all workflow steps"""
        purchase_request = self.get_object()
        approval_instance = purchase_request.get_approval_instance()
        
        if not approval_instance:
            return Response({
                'status': purchase_request.status,
                'approval_instance': None,
                'can_approve': False,
                'all_steps': []
            })
        
        current_step = approval_instance.get_current_step()
        current_approver = current_step.get_approver_for_document(purchase_request) if current_step else None
        can_approve = current_approver == request.user
        
        from apps.workflow.serializers import ApprovalInstanceSerializer
        approval_serializer = ApprovalInstanceSerializer(approval_instance)
        
        # Get all workflow steps (applicable to this document)
        all_steps = approval_instance.get_all_steps()
        
        # Get approval history for each step
        from apps.workflow.models import ApprovalHistory
        history_items = ApprovalHistory.objects.filter(
            approval_instance=approval_instance
        ).select_related('step', 'approver').order_by('step__sequence', '-action_date')
        
        # Create a map of step_id to latest history
        step_history_map = {}
        for history in history_items:
            step_id = history.step.id
            if step_id not in step_history_map:
                step_history_map[step_id] = history
        
        # Build step status list
        steps_status = []
        for step in all_steps:
            history = step_history_map.get(step.id)
            approver = step.get_approver_for_document(purchase_request)
            
            # Determine step status
            if history:
                if history.action == 'approved':
                    status = 'approved'
                elif history.action == 'rejected':
                    status = 'rejected'
                else:
                    status = 'pending'
            else:
                # Check if this step should be pending
                if step.sequence <= approval_instance.current_step_sequence:
                    status = 'pending'
                else:
                    status = 'not_started'
            
            steps_status.append({
                'id': step.id,
                'sequence': step.sequence,
                'name': step.name,
                'status': status,
                'approver': {
                    'id': approver.id if approver else None,
                    'username': approver.username if approver else None,
                    'full_name': approver.get_full_name() if approver and hasattr(approver, 'get_full_name') else (approver.username if approver else None),
                } if approver else None,
                'action_date': history.action_date.isoformat() if history and history.action_date else None,
                'notes': history.notes if history else None,
            })
        
        return Response({
            'status': purchase_request.status,
            'approval_instance': approval_serializer.data,
            'current_step': {
                'id': current_step.id if current_step else None,
                'name': current_step.name if current_step else None,
                'approver': current_approver.id if current_approver else None,
            },
            'can_approve': can_approve and not approval_instance.is_complete and not approval_instance.is_rejected,
            'all_steps': steps_status
        })
    
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def print_pdf(self, request, pk=None):
        """Generate and return PDF for purchase request"""
        from src.utils import generate_pdf
        
        purchase_request = self.get_object()
        lines = purchase_request.lines.all().order_by('sequence', 'id')
        
        # Get company settings
        company = CompanySettings.load()
        logo_data_uri = getCompanyLogoUrl()
        
        # Calculate totals - PurchaseRequest doesn't have TVA fields, so just sum subtotals
        total_amount = purchase_request.get_total_amount()
        total_before_tva = total_amount
        total_tva = Decimal('0')
        
        # Convert amount to words
        amount_in_words = decimalToText(float(total_amount))
        
        # Get approval history
        approval_history_text = ""
        try:
            approval_instance = purchase_request.get_approval_instance()
            if approval_instance:
                from apps.workflow.models import ApprovalHistory
                history_items = ApprovalHistory.objects.filter(
                    approval_instance=approval_instance,
                    action='approved'
                ).order_by('action_date', 'step__sequence').select_related('approver', 'step')
                
                if history_items.exists():
                    history_parts = []
                    for history in history_items:
                        if history.action_date and history.approver:
                            approver_name = history.approver.get_full_name() or history.approver.username
                            date_str = history.action_date.strftime('%d/%m/%Y')
                            history_parts.append(f"{approver_name} le {date_str}")
                    
                    if history_parts:
                        approval_history_text = " -> ".join(history_parts)
        except Exception:
            pass  # If approval instance doesn't exist or error, leave empty
        
        # Get signature template for purchase request document type
        signatures = []
        try:
            from apps.products.models import DocumentSignatureTemplate
            # Get active signature template for purchase request
            template = DocumentSignatureTemplate.objects.filter(
                document_type='purchase_request',
                active=True
            ).first()
            
            if template:
                signatures = template.get_signatures_ordered()
        except Exception:
            pass  # If error, continue without signatures
        
        # Prepare context
        context = {
            'request': purchase_request,
            'lines': lines,
            'company': company,
            'logo_data_uri': logo_data_uri,
            'department': purchase_request.department,
            'creator': purchase_request.creator,
            'total_before_tva': total_before_tva,
            'total_tva': total_tva,
            'total_amount': total_amount,
            'amount_in_words': amount_in_words,
            'approval_history_text': approval_history_text,
            'signatures': signatures,
        }
        # generate_pdf = generate_pdf(request, context, header='purchase/simple_header.html', main='purchase/demandeachat.html', filename='purchase_request_pdf')
        
        # return generate_pdf
        # Render HTML template
        html_string = render_to_string('purchase/purchase_request_pdf.html', context)
        
        # Check if WeasyPrint is available
        if not WEASYPRINT_AVAILABLE:
            return Response({
                'error': 'WeasyPrint is not installed. Please install it with: pip install weasyprint',
                'status': 'error'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        # Generate PDF using weasyprint
        try:
            from django.conf import settings
            pdf_file = BytesIO()
            base_url = getattr(settings, 'BASE_DIR', None)
            HTML(string=html_string, base_url=base_url).write_pdf(pdf_file)
            pdf_file.seek(0)
            
            # Create response
            response = HttpResponse(pdf_file.getvalue(), content_type='application/pdf')
            filename = f'Demande_d_Achat_{purchase_request.request_number or purchase_request.reference or "DRAFT"}.pdf'
            response['Content-Disposition'] = f'inline; filename="{filename}"'
            return response
        except Exception as e:
            return Response({
                'error': f'Error generating PDF: {str(e)}',
                'status': 'error'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['patch'], permission_classes=[IsAuthenticated])
    def update_completion_status(self, request, pk=None):
        """Update completion status for approved purchase request"""
        purchase_request = self.get_object()
        
        # Only allow updating completion status for approved requests
        if purchase_request.status != 'approved':
            return Response({
                'error': 'Le statut de complétion ne peut être modifié que pour les demandes approuvées',
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        completion_status_id = request.data.get('completion_status')
        
        try:
            if completion_status_id:
                from apps.references.models import DynamicStatus
                completion_status = DynamicStatus.objects.get(id=completion_status_id)
                purchase_request.completion_status = completion_status
            else:
                purchase_request.completion_status = None
            
            purchase_request.save()
            serializer = self.get_serializer(purchase_request)
            return Response({
                'message': 'Statut de complétion mis à jour avec succès',
                'data': serializer.data,
                'status': 'success'
            })
        except DynamicStatus.DoesNotExist:
            return Response({
                'error': 'Statut dynamique introuvable',
                'status': 'error'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'error': str(e),
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)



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
        
        # Filter by department - users only see their department's request lines
        # unless they are staff or have is_direction_des_achat flag
        user = self.request.user
        if not user.is_staff and not getattr(user, 'is_direction_des_achat', False):
            # Check if user has a department assigned
            if user.department:
                queryset = queryset.filter(request__department=user.department)
            else:
                # If user has no department, show nothing
                queryset = queryset.none()
        
        if is_expanded(self.request, 'request'):
            queryset = queryset.select_related('request')
            if is_expanded(self.request, 'request.department'):
                queryset = queryset.select_related('request__department')
            if is_expanded(self.request, 'request.creator'):
                queryset = queryset.select_related('request__creator')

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

        if is_expanded(self.request, 'purchase_requests'):
            queryset = queryset.prefetch_related('purchase_requests') 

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
                'limit': float(violation['limit']) if violation['limit'] else None,
                'warning_message': violation['warning_message'],
                'exceeded_limits': violation.get('exceeded_limits', []),  # New multi-level limits info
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
        """Get approval status and history with all workflow steps"""
        order = self.get_object()
        approval_instance = order.get_approval_instance()
        
        if not approval_instance:
            return Response({
                'status': order.status,
                'approval_instance': None,
                'can_approve': False,
                'all_steps': []
            })
        
        current_step = approval_instance.get_current_step()
        current_approver = current_step.get_approver_for_document(order) if current_step else None
        can_approve = current_approver == request.user
        
        from apps.workflow.serializers import ApprovalInstanceSerializer
        approval_serializer = ApprovalInstanceSerializer(approval_instance)
        
        # Get all workflow steps (applicable to this document)
        all_steps = approval_instance.get_all_steps()
        
        # Get approval history for each step
        from apps.workflow.models import ApprovalHistory
        history_items = ApprovalHistory.objects.filter(
            approval_instance=approval_instance
        ).select_related('step', 'approver').order_by('step__sequence', '-action_date')
        
        # Create a map of step_id to latest history
        step_history_map = {}
        for history in history_items:
            step_id = history.step.id
            if step_id not in step_history_map:
                step_history_map[step_id] = history
        
        # Build step status list
        steps_status = []
        for step in all_steps:
            history = step_history_map.get(step.id)
            approver = step.get_approver_for_document(order)
            
            # Determine step status
            if history:
                if history.action == 'approved':
                    status = 'approved'
                elif history.action == 'rejected':
                    status = 'rejected'
                else:
                    status = 'pending'
            else:
                # Check if this step should be pending
                if step.sequence <= approval_instance.current_step_sequence:
                    status = 'pending'
                else:
                    status = 'not_started'
            
            steps_status.append({
                'id': step.id,
                'sequence': step.sequence,
                'name': step.name,
                'status': status,
                'approver': {
                    'id': approver.id if approver else None,
                    'username': approver.username if approver else None,
                    'full_name': approver.get_full_name() if approver and hasattr(approver, 'get_full_name') else (approver.username if approver else None),
                } if approver else None,
                'action_date': history.action_date.isoformat() if history and history.action_date else None,
                'notes': history.notes if history else None,
            })
        
        return Response({
            'status': order.status,
            'approval_instance': approval_serializer.data,
            'current_step': {
                'id': current_step.id if current_step else None,
                'name': current_step.name if current_step else None,
                'approver': current_approver.id if current_approver else None,
            },
            'can_approve': can_approve and not approval_instance.is_complete and not approval_instance.is_rejected,
            'all_steps': steps_status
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
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def confirm_delivery_all_lines(self, request, pk=None):
        """Confirm delivery for all lines at once with a single receiving date"""
        order = self.get_object()
        
        received_date = request.data.get('received_date')
        if not received_date:
            return Response({
                'error': 'received_date is required',
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            with transaction.atomic():
                confirmations = []
                lines = order.lines.all()
                
                for line in lines:
                    # Calculate remaining quantity to receive
                    remaining = line.get_remaining_quantity()
                    
                    if remaining > 0:
                        confirmation = DeliveryConfirmation.objects.create(
                            order=order,
                            line=line,
                            received_quantity=remaining,
                            received_date=received_date,
                            delivery_note_number=request.data.get('delivery_note_number', ''),
                            confirmed_by=request.user,
                            notes=request.data.get('notes', '')
                        )
                        confirmations.append(confirmation)
                
                if not confirmations:
                    return Response({
                        'message': 'Toutes les lignes ont déjà été reçues',
                        'status': 'info'
                    })
                
                serializer = DeliveryConfirmationSerializer(confirmations, many=True, context={'request': request})
                return Response({
                    'message': f'{len(confirmations)} confirmation(s) de livraison créée(s)',
                    'confirmations': serializer.data,
                    'status': 'success'
                })
        except Exception as e:
            return Response({
                'error': str(e),
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def print_pdf(self, request, pk=None):
        """Generate and return PDF for purchase order"""
        order = self.get_object()
        lines = order.lines.all().order_by('sequence', 'id')
        
        # Get company settings
        company = CompanySettings.load()
        logo_data_uri = getCompanyLogoUrl()
        
        # Calculate totals
        subtotal_from_lines = order.get_subtotal_from_lines()
        discount_amount = order.calculate_discount_amount(subtotal_from_lines) if order.remise and order.remise > 0 else Decimal('0')
        total_before_tva = order.get_total_before_tva()
        total_tva = order.get_order_tva_amount()
        total_amount = order.get_total_amount()
        
        # Convert amount to words
        amount_in_words = decimalToText(float(total_amount))
        
        # Get signature template for purchase order document type
        signatures = []
        try:
            from apps.products.models import DocumentSignatureTemplate
            # Get active signature template for purchase order
            template = DocumentSignatureTemplate.objects.filter(
                document_type='purchase_order',
                active=True
            ).first()
            
            if template:
                signatures = template.get_signatures_ordered()
        except Exception:
            pass  # If error, continue without signatures
        
        # Prepare context
        context = {
            'order': order,
            'lines': lines,
            'company': company,
            'logo_data_uri': logo_data_uri,
            'supplier': order.supplier,
            'department': order.department,
            'creator': order.creator,
            'subtotal_from_lines': subtotal_from_lines,
            'discount_amount': discount_amount,
            'total_before_tva': total_before_tva,
            'total_tva': total_tva,
            'total_amount': total_amount,
            'amount_in_words': amount_in_words,
            'signatures': signatures,
        }
        
        # Render HTML template
        html_string = render_to_string('purchase/purchase_order_pdf.html', context)
        
        # Check if WeasyPrint is available
        if not WEASYPRINT_AVAILABLE:
            return Response({
                'error': 'WeasyPrint is not installed. Please install it with: pip install weasyprint',
                'status': 'error'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        # Generate PDF using weasyprint
        try:
            from django.conf import settings
            pdf_file = BytesIO()
            base_url = getattr(settings, 'BASE_DIR', None)
            HTML(string=html_string, base_url=base_url).write_pdf(pdf_file)
            pdf_file.seek(0)
            
            # Create response
            response = HttpResponse(pdf_file.getvalue(), content_type='application/pdf')
            filename = f'Bon_de_Commande_{order.order_number or order.reference or "DRAFT"}.pdf'
            response['Content-Disposition'] = f'inline; filename="{filename}"'
            return response
        except Exception as e:
            return Response({
                'error': f'Error generating PDF: {str(e)}',
                'status': 'error'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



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



class DeliveryConfirmationViewSet(viewsets.ModelViewSet):
    """
    API endpoint for DeliveryConfirmation model
    """
    queryset = DeliveryConfirmation.objects.all()
    serializer_class = DeliveryConfirmationSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = DeliveryConfirmationFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-received_date', '-created_at']

    def get_queryset(self):
        queryset = DeliveryConfirmation.objects.all()
        if is_expanded(self.request, 'order'):
            queryset = queryset.select_related('order')
        if is_expanded(self.request, 'line'):
            queryset = queryset.select_related('line')
        if is_expanded(self.request, 'confirmed_by'):
            queryset = queryset.select_related('confirmed_by')
        return queryset



class DeliveryNoteViewSet(viewsets.ModelViewSet):
    """
    API endpoint for DeliveryNote model
    """
    queryset = DeliveryNote.objects.all()
    serializer_class = DeliveryNoteSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = DeliveryNoteFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['note_number', 'notes']
    ordering_fields = ['id']
    ordering = ['-delivery_date', '-created_at']

    def get_queryset(self):
        queryset = DeliveryNote.objects.all()
        if is_expanded(self.request, 'order'):
            queryset = queryset.select_related('order')
        if is_expanded(self.request, 'created_by'):
            queryset = queryset.select_related('created_by')
        return queryset



class PaymentRequestViewSet(viewsets.ModelViewSet):
    """
    API endpoint for PaymentRequest model
    """
    queryset = PaymentRequest.objects.all()
    serializer_class = PaymentRequestSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = PaymentRequestFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['reference', 'request_number', 'notes']
    ordering_fields = ['id', 'date', 'created_at']
    ordering = ['-created_at']

    def get_queryset(self):
        queryset = PaymentRequest.objects.all()
        
        # Filter by department - users only see payment requests from their department
        # (via creator's department) unless they are staff or have is_direction_des_achat flag
        user = self.request.user
        if not user.is_staff and not getattr(user, 'is_direction_des_achat', False):
            # Check if user has a department assigned
            if user.department:
                queryset = queryset.filter(creator__department=user.department)
            else:
                # If user has no department, show nothing
                queryset = queryset.none()
        
        if is_expanded(self.request, 'creator'):
            queryset = queryset.select_related('creator') 
        if is_expanded(self.request, 'supplier'):
            queryset = queryset.select_related('supplier') 
        if is_expanded(self.request, 'workflow'):
            queryset = queryset.select_related('workflow') 

        return queryset
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def pending_for_me(self, request):
        """Get payment requests pending for current user's approval"""
        from apps.workflow.models import ApprovalInstance, ApprovalHistory
        from django.contrib.contenttypes.models import ContentType
        
        user = request.user
        payment_request_ct = ContentType.objects.get_for_model(PaymentRequest)
        
        pending_request_ids = ApprovalHistory.objects.filter(
            approval_instance__content_type=payment_request_ct,
            approval_instance__is_complete=False,
            approval_instance__is_rejected=False,
            action='pending',
            approver=user
        ).values_list('approval_instance__object_id', flat=True).distinct()
        
        queryset = PaymentRequest.objects.filter(id__in=pending_request_ids) if pending_request_ids else PaymentRequest.objects.none()
        
        if is_expanded(request, 'creator'):
            queryset = queryset.select_related('creator')
        if is_expanded(request, 'supplier'):
            queryset = queryset.select_related('supplier')
        if is_expanded(request, 'workflow'):
            queryset = queryset.select_related('workflow')
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def approved_by_me_but_pending(self, request):
        """Get payment requests that user has approved or rejected (approval history)"""
        from apps.workflow.models import ApprovalHistory
        from django.contrib.contenttypes.models import ContentType
        
        user = request.user
        payment_request_ct = ContentType.objects.get_for_model(PaymentRequest)
        
        # Get all payment request IDs where user has approved or rejected at least one step
        # This shows ALL requests the user has acted on, regardless of final status:
        # - Fully approved requests (status='approved')
        # - Requests still in approval (status='in_approval')
        # - Rejected requests (status='rejected')
        request_ids = ApprovalHistory.objects.filter(
            approval_instance__content_type=payment_request_ct,
            approver=user,
            action__in=['approved', 'rejected']
        ).values_list('approval_instance__object_id', flat=True).distinct()
        
        # Get all payment requests where user has approval history
        # No status filter - show all requests user has acted on
        queryset = PaymentRequest.objects.filter(id__in=request_ids)
        
        # Note: We don't apply department filter here because if a user has approved/rejected
        # a request, they should be able to see it in their history regardless of department.
        
        # Apply expansions
        if is_expanded(request, 'creator'):
            queryset = queryset.select_related('creator')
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
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def submit_for_approval(self, request, pk=None):
        """Submit payment request for approval"""
        payment_request = self.get_object()
        
        try:
            payment_request.submit_for_approval(request.user)
            payment_request.save()
            return Response({
                'message': 'Demande de paiement soumise pour approbation',
                'status': 'success'
            })
        except Exception as e:
            return Response({
                'error': str(e),
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def return_to_draft(self, request, pk=None):
        """Return payment request to draft for editing"""
        payment_request = self.get_object()
        
        try:
            payment_request.return_to_draft(request.user)
            payment_request.save()
            return Response({
                'message': 'Demande de paiement retournée au brouillon',
                'status': 'success'
            })
        except Exception as e:
            return Response({
                'error': str(e),
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def approval_status(self, request, pk=None):
        """Get approval status and history with all workflow steps"""
        payment_request = self.get_object()
        approval_instance = payment_request.get_approval_instance()
        
        if not approval_instance:
            return Response({
                'status': payment_request.status,
                'approval_instance': None,
                'can_approve': False,
                'all_steps': []
            })
        
        current_step = approval_instance.get_current_step()
        current_approver = current_step.get_approver_for_document(payment_request) if current_step else None
        can_approve = current_approver == request.user
        
        from apps.workflow.serializers import ApprovalInstanceSerializer
        approval_serializer = ApprovalInstanceSerializer(approval_instance)
        
        all_steps = approval_instance.get_all_steps()
        
        from apps.workflow.models import ApprovalHistory
        history_items = ApprovalHistory.objects.filter(
            approval_instance=approval_instance
        ).select_related('step', 'approver').order_by('step__sequence', '-action_date')
        
        step_history_map = {}
        for history in history_items:
            step_id = history.step.id
            if step_id not in step_history_map:
                step_history_map[step_id] = history
        
        steps_status = []
        for step in all_steps:
            history = step_history_map.get(step.id)
            approver = step.get_approver_for_document(payment_request)
            
            if history:
                if history.action == 'approved':
                    status = 'approved'
                elif history.action == 'rejected':
                    status = 'rejected'
                else:
                    status = 'pending'
            else:
                if step.sequence <= approval_instance.current_step_sequence:
                    status = 'pending'
                else:
                    status = 'not_started'
            
            steps_status.append({
                'id': step.id,
                'sequence': step.sequence,
                'name': step.name,
                'status': status,
                'approver': {
                    'id': approver.id if approver else None,
                    'username': approver.username if approver else None,
                    'full_name': approver.get_full_name() if approver and hasattr(approver, 'get_full_name') else (approver.username if approver else None),
                } if approver else None,
                'action_date': history.action_date.isoformat() if history and history.action_date else None,
                'notes': history.notes if history else None,
            })
        
        return Response({
            'status': payment_request.status,
            'approval_instance': approval_serializer.data,
            'current_step': {
                'id': current_step.id if current_step else None,
                'name': current_step.name if current_step else None,
                'approver': current_approver.id if current_approver else None,
            },
            'can_approve': can_approve and not approval_instance.is_complete and not approval_instance.is_rejected,
            'all_steps': steps_status
        })
    
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def print_pdf(self, request, pk=None):
        """Generate and return PDF for payment request"""
        payment_request = self.get_object()
        attachments = payment_request.attachments.all().order_by('-uploaded_at')
        invoice_attachments = attachments.filter(is_invoice=True)
        
        # Get company settings
        company = CompanySettings.load()
        logo_data_uri = getCompanyLogoUrl()
        
        # Calculate total amount from invoices
        total_amount = payment_request.get_total_amount()
        
        # Convert amount to words
        amount_in_words = decimalToText(float(total_amount))
        
        # Get signature template for payment request document type
        signatures = []
        try:
            from apps.products.models import DocumentSignatureTemplate
            template = DocumentSignatureTemplate.objects.filter(
                document_type='payment_request',
                active=True
            ).first()
            
            if template:
                signatures = [
                    {'label': sig.label}
                    for sig in template.get_signatures_ordered()
                ]
        except Exception:
            pass  # If error, continue without signatures
        
        # Get department from creator
        department = None
        if payment_request.creator and hasattr(payment_request.creator, 'department'):
            department = payment_request.creator.department
        
        # Prepare context
        context = {
            'payment_request': payment_request,
            'attachments': attachments,
            'invoice_attachments': invoice_attachments,
            'company': company,
            'logo_data_uri': logo_data_uri,
            'supplier': payment_request.supplier,
            'creator': payment_request.creator,
            'department': department,
            'total_amount': total_amount,
            'amount_in_words': amount_in_words,
            'signatures': signatures,
        }
        
        # Render HTML template - use the new mandat template
        html_string = render_to_string('purchase/payment_request_mandat_pdf.html', context)
        
        # Check if WeasyPrint is available
        if not WEASYPRINT_AVAILABLE:
            return Response({
                'error': 'WeasyPrint is not installed. Please install it with: pip install weasyprint',
                'status': 'error'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        # Generate PDF using weasyprint
        try:
            from django.conf import settings
            pdf_file = BytesIO()
            base_url = getattr(settings, 'BASE_DIR', None)
            HTML(string=html_string, base_url=base_url).write_pdf(pdf_file)
            pdf_file.seek(0)
            
            # Create response
            response = HttpResponse(pdf_file.getvalue(), content_type='application/pdf')
            filename = f'Demande_de_Paiement_{payment_request.request_number or payment_request.reference or "DRAFT"}.pdf'
            response['Content-Disposition'] = f'inline; filename="{filename}"'
            return response
        except Exception as e:
            return Response({
                'error': f'Error generating PDF: {str(e)}',
                'status': 'error'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class PaymentRequestAttachmentViewSet(viewsets.ModelViewSet):
    """
    API endpoint for PaymentRequestAttachment model
    """
    queryset = PaymentRequestAttachment.objects.all()
    serializer_class = PaymentRequestAttachmentSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = PaymentRequestAttachmentFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['label', 'filename', 'invoice_number']
    ordering_fields = ['id', 'uploaded_at']
    ordering = ['-uploaded_at']

    def get_queryset(self):
        queryset = PaymentRequestAttachment.objects.all()
        
        # Filter by payment_request if provided
        payment_request_id = self.request.query_params.get('payment_request', None)
        if payment_request_id:
            queryset = queryset.filter(payment_request_id=payment_request_id)
        
        if is_expanded(self.request, 'payment_request'):
            queryset = queryset.select_related('payment_request') 
        if is_expanded(self.request, 'uploaded_by'):
            queryset = queryset.select_related('uploaded_by') 

        return queryset

