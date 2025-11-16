"""
Auto-generated serializers for workflow app
Generated on: 2025-11-02 11:14:28
"""

from .models import *
from src.utils import ModelPropertiesMixin




class WorkflowTemplateSerializer(ModelPropertiesMixin):
    class Meta:
        model = WorkflowTemplate
        fields = '__all__'
        properties = []
        


class WorkflowStepSerializer(ModelPropertiesMixin):
    class Meta:
        model = WorkflowStep
        fields = '__all__'
        properties = []
        
        expandable_fields = {
            'workflow': ('apps.workflow.serializers.WorkflowTemplateSerializer', {'many': False}),
            'approver': ('apps.authentication.serializers.UserSerializer', {'many': False}),
            'department': ('apps.core.serializers.DepartmentSerializer', {'many': False}),
        }



class ApprovalInstanceSerializer(ModelPropertiesMixin):
    class Meta:
        model = ApprovalInstance
        fields = '__all__'
        properties = []
        
        expandable_fields = {
            'content_type': ('apps.workflow.serializers.ContentTypeSerializer', {'many': False}),
            'workflow': ('apps.workflow.serializers.WorkflowTemplateSerializer', {'many': False}),
        }



class ApprovalHistorySerializer(ModelPropertiesMixin):
    class Meta:
        model = ApprovalHistory
        fields = '__all__'
        properties = []
        
        expandable_fields = {
            'approval_instance': ('apps.workflow.serializers.ApprovalInstanceSerializer', {'many': False}),
            'step': ('apps.workflow.serializers.WorkflowStepSerializer', {'many': False}),
            'approver': ('apps.authentication.serializers.UserSerializer', {'many': False}),
        }


class InterimSerializer(ModelPropertiesMixin):
    class Meta:
        model = Interim
        fields = '__all__'
        properties = []
        
        expandable_fields = {
            'department': ('apps.core.serializers.DepartmentSerializer', {'many': False}),
            'acting_user': ('apps.authentication.serializers.UserSerializer', {'many': False}),
            'created_by': ('apps.authentication.serializers.UserSerializer', {'many': False}),
        }


