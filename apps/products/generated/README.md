# Django REST Framework Boilerplate - products App

**Auto-generated on:** 2025-11-02 11:14:15

## 📋 Overview

This directory contains auto-generated DRF boilerplate code for the `products` app.

### Generated Files

- `__init__.py` - Package initialization
- `serializers.py` - Model serializers
- `filters.py` - FilterSets for filtering
- `views.py` - ViewSets for CRUD operations
- `urls.py` - URL routing configuration
- `README.md` - This documentation

### Models Included

1. **DocumentType**
2. **ProductCategory**
3. **CategoryDocument**

**Total:** 3 model(s)

---

## 🚀 Integration Steps

### 1. Install Required Packages

Make sure these packages are installed:

```bash
pip install djangorestframework django-filter
```

### 2. Update settings.py

Add to `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    # ...
    'rest_framework',
    'django_filters',
    'products',
    # ...
]
```

Configure DRF settings:

```python
REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}
```

### 3. Add to URLs

In your main `urls.py`:

```python
from django.urls import path, include

urlpatterns = [
    # ...
    path('api/products/', include('products.generated.urls')),
    # ...
]
```

---

## 📡 API Endpoints

### DocumentType

**Base URL:** `/api/products/document-type/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/products/document-type/` | List all DocumentType instances |
| POST | `/api/products/document-type/` | Create a new DocumentType |
| GET | `/api/products/document-type/{id}/` | Retrieve a specific DocumentType |
| PUT | `/api/products/document-type/{id}/` | Update a DocumentType (full) |
| PATCH | `/api/products/document-type/{id}/` | Update a DocumentType (partial) |
| DELETE | `/api/products/document-type/{id}/` | Delete a DocumentType |

**Search Fields:** name, code, description

**Filterable Fields:** id, name, code, active

**Ordering Fields:** id, name, code, active

### ProductCategory

**Base URL:** `/api/products/product-category/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/products/product-category/` | List all ProductCategory instances |
| POST | `/api/products/product-category/` | Create a new ProductCategory |
| GET | `/api/products/product-category/{id}/` | Retrieve a specific ProductCategory |
| PUT | `/api/products/product-category/{id}/` | Update a ProductCategory (full) |
| PATCH | `/api/products/product-category/{id}/` | Update a ProductCategory (partial) |
| DELETE | `/api/products/product-category/{id}/` | Delete a ProductCategory |

**Search Fields:** name, code, warning_message

**Filterable Fields:** id, name, code, spending_limit, active, created_at, updated_at

**Ordering Fields:** id, name, code, spending_limit, active, created_at, updated_at

### CategoryDocument

**Base URL:** `/api/products/category-document/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/products/category-document/` | List all CategoryDocument instances |
| POST | `/api/products/category-document/` | Create a new CategoryDocument |
| GET | `/api/products/category-document/{id}/` | Retrieve a specific CategoryDocument |
| PUT | `/api/products/category-document/{id}/` | Update a CategoryDocument (full) |
| PATCH | `/api/products/category-document/{id}/` | Update a CategoryDocument (partial) |
| DELETE | `/api/products/category-document/{id}/` | Delete a CategoryDocument |

**Search Fields:** None

**Filterable Fields:** id, category, document_type, required, order

**Ordering Fields:** id, category, document_type, required, order

---

## 💻 Usage Examples

### cURL Examples

**List all items:**
```bash
curl -X GET "http://localhost:8000/api/products/document-type/" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

**Create new item:**
```bash
curl -X POST "http://localhost:8000/api/products/document-type/" \
  -H "Authorization: Token YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"field": "value"}'
```

**Retrieve specific item:**
```bash
curl -X GET "http://localhost:8000/api/products/document-type/1/" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

**Update item:**
```bash
curl -X PATCH "http://localhost:8000/api/products/document-type/1/" \
  -H "Authorization: Token YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"field": "new_value"}'
```

**Delete item:**
```bash
curl -X DELETE "http://localhost:8000/api/products/document-type/1/" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

### Python Requests Examples

```python
import requests

BASE_URL = "http://localhost:8000/api/products/document-type/"
TOKEN = "YOUR_TOKEN_HERE"
HEADERS = {"Authorization": f"Token {TOKEN}"}

# List all
response = requests.get(BASE_URL, headers=HEADERS)
print(response.json())

# Create
data = {"field": "value"}
response = requests.post(BASE_URL, json=data, headers=HEADERS)
print(response.json())

# Retrieve
response = requests.get(f"{BASE_URL}1/", headers=HEADERS)
print(response.json())

# Update
data = {"field": "new_value"}
response = requests.patch(f"{BASE_URL}1/", json=data, headers=HEADERS)
print(response.json())

# Delete
response = requests.delete(f"{BASE_URL}1/", headers=HEADERS)
print(response.status_code)
```

### JavaScript Fetch Examples

```javascript
const BASE_URL = 'http://localhost:8000/api/products/document-type/';
const TOKEN = 'YOUR_TOKEN_HERE';
const HEADERS = {
  'Authorization': `Token ${TOKEN}`,
  'Content-Type': 'application/json'
};

// List all
fetch(BASE_URL, { headers: HEADERS })
  .then(response => response.json())
  .then(data => console.log(data));

// Create
fetch(BASE_URL, {
  method: 'POST',
  headers: HEADERS,
  body: JSON.stringify({ field: 'value' })
})
  .then(response => response.json())
  .then(data => console.log(data));

// Retrieve
fetch(`${BASE_URL}1/`, { headers: HEADERS })
  .then(response => response.json())
  .then(data => console.log(data));

// Update
fetch(`${BASE_URL}1/`, {
  method: 'PATCH',
  headers: HEADERS,
  body: JSON.stringify({ field: 'new_value' })
})
  .then(response => response.json())
  .then(data => console.log(data));

// Delete
fetch(`${BASE_URL}1/`, {
  method: 'DELETE',
  headers: HEADERS
})
  .then(response => console.log(response.status));
```

---

## 🔍 Filtering, Searching & Ordering

### Filtering

Filter by any filterable field:

```bash
# Filter examples
GET /api/products/document-type/?field=value
GET /api/products/document-type/?field__gt=100
GET /api/products/document-type/?field__contains=text
```

### Searching

Search across searchable fields:

```bash
GET /api/products/document-type/?search=query
```

### Ordering

Order by any ordering field:

```bash
# Ascending order
GET /api/products/document-type/?ordering=field

# Descending order
GET /api/products/document-type/?ordering=-field

# Multiple fields
GET /api/products/document-type/?ordering=-created_at,name
```

### Pagination

```bash
# Page 1
GET /api/products/document-type/?page=1

# Custom page size
GET /api/products/document-type/?page=1&page_size=50
```

---

## 🎨 Customization Tips

### Add Custom Actions

In `views.py`, add custom actions to ViewSets:

```python
from rest_framework.decorators import action
from rest_framework.response import Response

class MyModelViewSet(viewsets.ModelViewSet):
    # ... existing code ...
    
    @action(detail=False, methods=['get'])
    def custom_list(self, request):
        # Custom logic
        return Response({'message': 'Custom action'})
    
    @action(detail=True, methods=['post'])
    def custom_detail(self, request, pk=None):
        # Custom logic for specific instance
        instance = self.get_object()
        return Response({'message': f'Action on {instance}'})
```

### Customize Serializers

Add custom fields or methods:

```python
class MyModelSerializer(serializers.ModelSerializer):
    custom_field = serializers.SerializerMethodField()
    
    class Meta:
        model = MyModel
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_custom_field(self, obj):
        return "computed value"
```

### Override ViewSet Methods

```python
class MyModelViewSet(viewsets.ModelViewSet):
    # ... existing code ...
    
    def perform_create(self, serializer):
        # Custom logic before saving
        serializer.save(user=self.request.user)
    
    def get_queryset(self):
        # Custom queryset logic
        queryset = super().get_queryset()
        return queryset.filter(user=self.request.user)
```

---

## 🐛 Troubleshooting

### Common Issues

**1. Authentication errors**
- Make sure you're sending the authentication token
- Check `DEFAULT_AUTHENTICATION_CLASSES` in settings
- Verify the token is valid

**2. Permission denied**
- Check `permission_classes` in ViewSets
- Ensure user has proper permissions
- Verify authentication is working

**3. Import errors**
- Make sure the app is in `INSTALLED_APPS`
- Check that all required packages are installed
- Verify the Python path is correct

**4. Filtering not working**
- Ensure `django-filter` is installed
- Check `DEFAULT_FILTER_BACKENDS` in settings
- Verify FilterSet configuration

### Debug Mode

Enable DRF browsable API for testing:

```python
# settings.py
REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',  # For browsable API
    ],
}
```

Visit the API URLs in your browser while authenticated to see the browsable interface.

---

## 📝 Notes

- All endpoints require authentication by default
- Modify `permission_classes` in ViewSets to change permissions
- Customize serializers to add validation or computed fields
- Add custom actions using `@action` decorator
- Override ViewSet methods for custom behavior

---

**Generated by:** Django REST Framework Boilerplate Generator  
**Timestamp:** 2025-11-02 11:14:15
