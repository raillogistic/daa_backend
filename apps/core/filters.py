"""
Auto-generated filters for core app
Generated on: 2025-11-02 11:11:29
"""

from .models import *
from .serializers import *
from src.utils import generate_filter_set

DepartmentFilter = generate_filter_set(Department)
CompanySettingsFilter = generate_filter_set(CompanySettings)
