# Django REST Framework Boilerplate - core App

**Auto-generated on:** 2025-11-02 11:11:29

## 📋 Overview

This directory contains auto-generated DRF boilerplate code for the `core` app.

### Generated Files

- `__init__.py` - Package initialization
- `serializers.py` - Model serializers
- `filters.py` - FilterSets for filtering
- `views.py` - ViewSets for CRUD operations
- `urls.py` - URL routing configuration
- `README.md` - This documentation

### Models Included

1. **Department**
2. **Employee**
3. **CompanySettings**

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
    'core',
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
    path('api/core/', include('core.generated.urls')),
    # ...
]
```

---

## 📡 API Endpoints

### Department

**Base URL:** `/api/core/department/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/core/department/` | List all Department instances |
| POST | `/api/core/department/` | Create a new Department |
| GET | `/api/core/department/{id}/` | Retrieve a specific Department |
| PUT | `/api/core/department/{id}/` | Update a Department (full) |
| PATCH | `/api/core/department/{id}/` | Update a Department (partial) |
| DELETE | `/api/core/department/{id}/` | Delete a Department |

**Search Fields:** name, code

**Filterable Fields:** id, name, code, manager, active, created_at, updated_at

**Ordering Fields:** id, name, code, manager, active, created_at, updated_at

### Employee

**Base URL:** `/api/core/employee/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/core/employee/` | List all Employee instances |
| POST | `/api/core/employee/` | Create a new Employee |
| GET | `/api/core/employee/{id}/` | Retrieve a specific Employee |
| PUT | `/api/core/employee/{id}/` | Update a Employee (full) |
| PATCH | `/api/core/employee/{id}/` | Update a Employee (partial) |
| DELETE | `/api/core/employee/{id}/` | Delete a Employee |

**Search Fields:** employee_number, position

**Filterable Fields:** id, user, department, employee_number, position, active, created_at, updated_at

**Ordering Fields:** id, user, department, employee_number, position, active, created_at, updated_at

### CompanySettings

**Base URL:** `/api/core/company-settings/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/core/company-settings/` | List all CompanySettings instances |
| POST | `/api/core/company-settings/` | Create a new CompanySettings |
| GET | `/api/core/company-settings/{id}/` | Retrieve a specific CompanySettings |
| PUT | `/api/core/company-settings/{id}/` | Update a CompanySettings (full) |
| PATCH | `/api/core/company-settings/{id}/` | Update a CompanySettings (partial) |
| DELETE | `/api/core/company-settings/{id}/` | Delete a CompanySettings |

**Search Fields:** company_name, secondary_name, phone, email, website, address, bank_account, bank_name, rib, rc, nif, ai, nis

**Filterable Fields:** id, company_name, secondary_name, phone, email, website, bank_account, bank_name, rib, capital, rc, nif, ai, nis, created_at, updated_at

**Ordering Fields:** id, company_name, secondary_name, phone, email, website, bank_account, bank_name, rib, capital, rc, nif, ai, nis, created_at, updated_at

---

## 💻 Usage Examples

### cURL Examples

**List all items:**
```bash
curl -X GET "http://localhost:8000/api/core/department/" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

**Create new item:**
```bash
curl -X POST "http://localhost:8000/api/core/department/" \
  -H "Authorization: Token YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"field": "value"}'
```

**Retrieve specific item:**
```bash
curl -X GET "http://localhost:8000/api/core/department/1/" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

**Update item:**
```bash
curl -X PATCH "http://localhost:8000/api/core/department/1/" \
  -H "Authorization: Token YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"field": "new_value"}'
```

**Delete item:**
```bash
curl -X DELETE "http://localhost:8000/api/core/department/1/" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

### Python Requests Examples

```python
import requests

BASE_URL = "http://localhost:8000/api/core/department/"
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
const BASE_URL = 'http://localhost:8000/api/core/department/';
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
GET /api/core/department/?field=value
GET /api/core/department/?field__gt=100
GET /api/core/department/?field__contains=text
```

### Searching

Search across searchable fields:

```bash
GET /api/core/department/?search=query
```

### Ordering

Order by any ordering field:

```bash
# Ascending order
GET /api/core/department/?ordering=field

# Descending order
GET /api/core/department/?ordering=-field

# Multiple fields
GET /api/core/department/?ordering=-created_at,name
```

### Pagination

```bash
# Page 1
GET /api/core/department/?page=1

# Custom page size
GET /api/core/department/?page=1&page_size=50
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
**Timestamp:** 2025-11-02 11:11:29
