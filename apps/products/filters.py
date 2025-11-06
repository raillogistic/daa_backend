"""
Auto-generated filters for products app
Generated on: 2025-11-02 11:14:15
"""

from .models import *
from .serializers import *
from src.utils import generate_filter_set

DocumentTypeFilter = generate_filter_set(DocumentType)
ProductCategoryFilter = generate_filter_set(ProductCategory)
CategoryDocumentFilter = generate_filter_set(CategoryDocument)
