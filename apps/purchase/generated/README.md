# Django REST Framework Boilerplate - purchase App

**Auto-generated on:** 2025-11-02 11:13:25

## 📋 Overview

This directory contains auto-generated DRF boilerplate code for the `purchase` app.

### Generated Files

- `__init__.py` - Package initialization
- `serializers.py` - Model serializers
- `filters.py` - FilterSets for filtering
- `views.py` - ViewSets for CRUD operations
- `urls.py` - URL routing configuration
- `README.md` - This documentation

### Models Included

1. **PurchaseRequest**
2. **PurchaseRequestLine**
3. **RequestAttachment**
4. **PurchaseOrder**
5. **PurchaseOrderLine**
6. **OrderAttachment**

**Total:** 6 model(s)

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
    'purchase',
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
    path('api/purchase/', include('purchase.generated.urls')),
    # ...
]
```

---

## 📡 API Endpoints

### PurchaseRequest

**Base URL:** `/api/purchase/purchase-request/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/purchase/purchase-request/` | List all PurchaseRequest instances |
| POST | `/api/purchase/purchase-request/` | Create a new PurchaseRequest |
| GET | `/api/purchase/purchase-request/{id}/` | Retrieve a specific PurchaseRequest |
| PUT | `/api/purchase/purchase-request/{id}/` | Update a PurchaseRequest (full) |
| PATCH | `/api/purchase/purchase-request/{id}/` | Update a PurchaseRequest (partial) |
| DELETE | `/api/purchase/purchase-request/{id}/` | Delete a PurchaseRequest |

**Search Fields:** reference, status, title, description, notes

**Filterable Fields:** id, reference, creator, department, supplier, workflow, status, title, created_at, updated_at, submitted_at, approved_at, rejected_at

**Ordering Fields:** id, reference, creator, department, supplier, workflow, status, title, created_at, updated_at, submitted_at, approved_at, rejected_at

### PurchaseRequestLine

**Base URL:** `/api/purchase/purchase-request-line/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/purchase/purchase-request-line/` | List all PurchaseRequestLine instances |
| POST | `/api/purchase/purchase-request-line/` | Create a new PurchaseRequestLine |
| GET | `/api/purchase/purchase-request-line/{id}/` | Retrieve a specific PurchaseRequestLine |
| PUT | `/api/purchase/purchase-request-line/{id}/` | Update a PurchaseRequestLine (full) |
| PATCH | `/api/purchase/purchase-request-line/{id}/` | Update a PurchaseRequestLine (partial) |
| DELETE | `/api/purchase/purchase-request-line/{id}/` | Delete a PurchaseRequestLine |

**Search Fields:** product_description, notes

**Filterable Fields:** id, request, sequence, product_description, category, quantity, unit_price, subtotal, created_at, updated_at

**Ordering Fields:** id, request, sequence, product_description, category, quantity, unit_price, subtotal, created_at, updated_at

### RequestAttachment

**Base URL:** `/api/purchase/request-attachment/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/purchase/request-attachment/` | List all RequestAttachment instances |
| POST | `/api/purchase/request-attachment/` | Create a new RequestAttachment |
| GET | `/api/purchase/request-attachment/{id}/` | Retrieve a specific RequestAttachment |
| PUT | `/api/purchase/request-attachment/{id}/` | Update a RequestAttachment (full) |
| PATCH | `/api/purchase/request-attachment/{id}/` | Update a RequestAttachment (partial) |
| DELETE | `/api/purchase/request-attachment/{id}/` | Delete a RequestAttachment |

**Search Fields:** filename, notes

**Filterable Fields:** id, request, document_type, filename, uploaded_by, uploaded_at

**Ordering Fields:** id, request, document_type, filename, uploaded_by, uploaded_at

### PurchaseOrder

**Base URL:** `/api/purchase/purchase-order/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/purchase/purchase-order/` | List all PurchaseOrder instances |
| POST | `/api/purchase/purchase-order/` | Create a new PurchaseOrder |
| GET | `/api/purchase/purchase-order/{id}/` | Retrieve a specific PurchaseOrder |
| PUT | `/api/purchase/purchase-order/{id}/` | Update a PurchaseOrder (full) |
| PATCH | `/api/purchase/purchase-order/{id}/` | Update a PurchaseOrder (partial) |
| DELETE | `/api/purchase/purchase-order/{id}/` | Delete a PurchaseOrder |

**Search Fields:** order_number, reference, status, title, description, notes

**Filterable Fields:** id, order_number, reference, creator, department, supplier, purchase_request, workflow, status, title, created_at, updated_at, submitted_at, approved_at, rejected_at

**Ordering Fields:** id, order_number, reference, creator, department, supplier, purchase_request, workflow, status, title, created_at, updated_at, submitted_at, approved_at, rejected_at

### PurchaseOrderLine

**Base URL:** `/api/purchase/purchase-order-line/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/purchase/purchase-order-line/` | List all PurchaseOrderLine instances |
| POST | `/api/purchase/purchase-order-line/` | Create a new PurchaseOrderLine |
| GET | `/api/purchase/purchase-order-line/{id}/` | Retrieve a specific PurchaseOrderLine |
| PUT | `/api/purchase/purchase-order-line/{id}/` | Update a PurchaseOrderLine (full) |
| PATCH | `/api/purchase/purchase-order-line/{id}/` | Update a PurchaseOrderLine (partial) |
| DELETE | `/api/purchase/purchase-order-line/{id}/` | Delete a PurchaseOrderLine |

**Search Fields:** product_description, notes

**Filterable Fields:** id, order, sequence, product_description, category, quantity, unit_price, subtotal, created_at, updated_at

**Ordering Fields:** id, order, sequence, product_description, category, quantity, unit_price, subtotal, created_at, updated_at

### OrderAttachment

**Base URL:** `/api/purchase/order-attachment/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/purchase/order-attachment/` | List all OrderAttachment instances |
| POST | `/api/purchase/order-attachment/` | Create a new OrderAttachment |
| GET | `/api/purchase/order-attachment/{id}/` | Retrieve a specific OrderAttachment |
| PUT | `/api/purchase/order-attachment/{id}/` | Update a OrderAttachment (full) |
| PATCH | `/api/purchase/order-attachment/{id}/` | Update a OrderAttachment (partial) |
| DELETE | `/api/purchase/order-attachment/{id}/` | Delete a OrderAttachment |

**Search Fields:** filename, notes

**Filterable Fields:** id, order, document_type, filename, uploaded_by, uploaded_at

**Ordering Fields:** id, order, document_type, filename, uploaded_by, uploaded_at

---

## 💻 Usage Examples

### cURL Examples

**List all items:**
```bash
curl -X GET "http://localhost:8000/api/purchase/purchase-request/" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

**Create new item:**
```bash
curl -X POST "http://localhost:8000/api/purchase/purchase-request/" \
  -H "Authorization: Token YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"field": "value"}'
```

**Retrieve specific item:**
```bash
curl -X GET "http://localhost:8000/api/purchase/purchase-request/1/" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

**Update item:**
```bash
curl -X PATCH "http://localhost:8000/api/purchase/purchase-request/1/" \
  -H "Authorization: Token YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"field": "new_value"}'
```

**Delete item:**
```bash
curl -X DELETE "http://localhost:8000/api/purchase/purchase-request/1/" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

### Python Requests Examples

```python
import requests

BASE_URL = "http://localhost:8000/api/purchase/purchase-request/"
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
const BASE_URL = 'http://localhost:8000/api/purchase/purchase-request/';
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
GET /api/purchase/purchase-request/?field=value
GET /api/purchase/purchase-request/?field__gt=100
GET /api/purchase/purchase-request/?field__contains=text
```

### Searching

Search across searchable fields:

```bash
GET /api/purchase/purchase-request/?search=query
```

### Ordering

Order by any ordering field:

```bash
# Ascending order
GET /api/purchase/purchase-request/?ordering=field

# Descending order
GET /api/purchase/purchase-request/?ordering=-field

# Multiple fields
GET /api/purchase/purchase-request/?ordering=-created_at,name
```

### Pagination

```bash
# Page 1
GET /api/purchase/purchase-request/?page=1

# Custom page size
GET /api/purchase/purchase-request/?page=1&page_size=50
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
**Timestamp:** 2025-11-02 11:13:25
