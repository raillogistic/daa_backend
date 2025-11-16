"""
Auto-generated filters for workflow app
Generated on: 2025-11-02 11:14:28
"""

from .models import *
from .serializers import *
from src.utils import generate_filter_set

WorkflowTemplateFilter = generate_filter_set(WorkflowTemplate)
WorkflowStepFilter = generate_filter_set(WorkflowStep)
ApprovalInstanceFilter = generate_filter_set(ApprovalInstance)
ApprovalHistoryFilter = generate_filter_set(ApprovalHistory)
InterimFilter = generate_filter_set(Interim)
