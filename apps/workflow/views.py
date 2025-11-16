"""
Auto-generated views for workflow app
Generated on: 2025-11-02 11:14:28
"""

from .serializers import * 
from .models import * 
from .filters import *
from rest_framework.request import Request
from rest_framework.permissions import IsAuthenticated
from rest_framework import viewsets, status
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_flex_fields import is_expanded
from django.db import transaction



class WorkflowTemplateViewSet(viewsets.ModelViewSet):
    """
    API endpoint for WorkflowTemplate model
    """
    queryset = WorkflowTemplate.objects.filter(is_deleted=False)
    serializer_class = WorkflowTemplateSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = WorkflowTemplateFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']
    
    def get_queryset(self):
        """Filter out soft-deleted workflows"""
        return WorkflowTemplate.objects.filter(is_deleted=False)
    
    def destroy(self, request, *args, **kwargs):
        """Override destroy to use soft delete"""
        instance = self.get_object()
        instance.delete(hard=False)  # Soft delete
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def set_active(self, request, pk=None):
        """Set workflow as active (deactivates other workflows with same document_type)"""
        instance = self.get_object()
        
        if instance.is_deleted:
            return Response({
                'error': 'Impossible d\'activer un workflow supprimé',
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            with transaction.atomic():
                instance.active = True
                instance.save()  # This will trigger the save() logic to deactivate others
            return Response({
                'message': 'Workflow défini comme actif avec succès',
                'status': 'success'
            })
        except Exception as e:
            return Response({
                'error': f'Erreur lors de l\'activation: {str(e)}',
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)




class WorkflowStepViewSet(viewsets.ModelViewSet):
    """
    API endpoint for WorkflowStep model
    """
    queryset = WorkflowStep.objects.filter(is_deleted=False)
    serializer_class = WorkflowStepSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = WorkflowStepFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


    def get_queryset(self):
        queryset = WorkflowStep.objects.filter(is_deleted=False)
        if is_expanded(self.request, 'workflow'):
            queryset = queryset.select_related('workflow') 

        if is_expanded(self.request, 'approver'):
            queryset = queryset.select_related('approver') 

        if is_expanded(self.request, 'department'):
            queryset = queryset.select_related('department') 

        return queryset
    
    def destroy(self, request, *args, **kwargs):
        """Override destroy to use soft delete"""
        instance = self.get_object()
        instance.delete(hard=False)  # Soft delete
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def swap_sequences(self, request):
        """
        Swap sequences between two workflow steps atomically.
        Expects: {'step1_id': <id>, 'step2_id': <id>}
        """
        step1_id = request.data.get('step1_id')
        step2_id = request.data.get('step2_id')
        
        if not step1_id or not step2_id:
            return Response({
                'error': 'step1_id et step2_id sont requis',
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            step1 = self.get_queryset().get(id=step1_id)
            step2 = self.get_queryset().get(id=step2_id)
        except WorkflowStep.DoesNotExist:
            return Response({
                'error': 'Une ou plusieurs étapes introuvables',
                'status': 'error'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Verify both steps belong to the same workflow
        if step1.workflow_id != step2.workflow_id:
            return Response({
                'error': 'Les étapes doivent appartenir au même workflow',
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Swap sequences atomically using a transaction
        try:
            with transaction.atomic():
                # Use a temporary sequence value to avoid unique constraint violation
                temp_sequence = -999999  # Temporary value that shouldn't conflict
                
                # Store original sequences
                seq1 = step1.sequence
                seq2 = step2.sequence
                
                # Swap using temporary value
                step1.sequence = temp_sequence
                step1.save(update_fields=['sequence'])
                
                step2.sequence = seq1
                step2.save(update_fields=['sequence'])
                
                step1.sequence = seq2
                step1.save(update_fields=['sequence'])
            
            return Response({
                'message': 'Séquences échangées avec succès',
                'status': 'success',
                'step1': {
                    'id': step1.id,
                    'sequence': step1.sequence
                },
                'step2': {
                    'id': step2.id,
                    'sequence': step2.sequence
                }
            })
        except Exception as e:
            return Response({
                'error': f'Erreur lors de l\'échange des séquences: {str(e)}',
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)




class ApprovalInstanceViewSet(viewsets.ModelViewSet):
    """
    API endpoint for ApprovalInstance model
    """
    queryset = ApprovalInstance.objects.all()
    serializer_class = ApprovalInstanceSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = ApprovalInstanceFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


    def get_queryset(self):
        queryset = ApprovalInstance.objects.all()
        if is_expanded(self.request, 'content_type'):
            queryset = queryset.select_related('content_type') 

        if is_expanded(self.request, 'workflow'):
            queryset = queryset.select_related('workflow') 


        return queryset
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def approve(self, request, pk=None):
        """Approve current step"""
        instance = self.get_object()
        notes = request.data.get('notes', '')
        
        try:
            instance.approve_current_step(request.user, notes)
            return Response({
                'message': 'Étape approuvée avec succès',
                'status': 'success'
            })
        except Exception as e:
            return Response({
                'error': str(e),
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def reject(self, request, pk=None):
        """Reject current step"""
        instance = self.get_object()
        reason = request.data.get('reason', '')
        
        if not reason:
            return Response({
                'error': 'Une raison est requise pour le rejet',
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            instance.reject_current_step(request.user, reason)
            return Response({
                'message': 'Étape rejetée avec succès',
                'status': 'success'
            })
        except Exception as e:
            return Response({
                'error': str(e),
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def pending_for_me(self, request):
        """Get approval instances pending for current user"""
        queryset = self.get_queryset().filter(
            is_complete=False,
            is_rejected=False
        )
        
        # Filter to instances where current user is the pending approver
        pending_instances = []
        for instance in queryset:
            current_step = instance.get_current_step()
            if current_step and current_step.approver == request.user:
                pending_instances.append(instance.id)
        
        queryset = queryset.filter(id__in=pending_instances)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)



class ApprovalHistoryViewSet(viewsets.ModelViewSet):
    """
    API endpoint for ApprovalHistory model
    """
    queryset = ApprovalHistory.objects.all()
    serializer_class = ApprovalHistorySerializer
    permission_classes = [IsAuthenticated]
    filterset_class = ApprovalHistoryFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']


    def get_queryset(self):
        queryset = ApprovalHistory.objects.all()
        
        # Explicitly filter by approval_instance if provided in query params
        approval_instance_id = self.request.query_params.get('approval_instance')
        if approval_instance_id:
            try:
                queryset = queryset.filter(approval_instance_id=int(approval_instance_id))
            except (ValueError, TypeError):
                pass  # Invalid ID, ignore filter
        
        if is_expanded(self.request, 'approval_instance'):
            queryset = queryset.select_related('approval_instance') 

        if is_expanded(self.request, 'step'):
            queryset = queryset.select_related('step') 

        if is_expanded(self.request, 'approver'):
            queryset = queryset.select_related('approver') 

        if is_expanded(self.request, 'department'):
            queryset = queryset.select_related('department') 

        return queryset


class InterimViewSet(viewsets.ModelViewSet):
    """
    API endpoint for Interim model
    """
    queryset = Interim.objects.all()
    serializer_class = InterimSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = InterimFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['notes']
    ordering_fields = ['id', 'start_date', 'end_date', 'department']
    ordering = ['-start_date', 'department']
    
    def get_queryset(self):
        queryset = Interim.objects.all()
        if is_expanded(self.request, 'department'):
            queryset = queryset.select_related('department')
        if is_expanded(self.request, 'acting_user'):
            queryset = queryset.select_related('acting_user')
        if is_expanded(self.request, 'created_by'):
            queryset = queryset.select_related('created_by')
        return queryset
    
    def perform_create(self, serializer):
        """Set created_by to current user"""
        serializer.save(created_by=self.request.user)
