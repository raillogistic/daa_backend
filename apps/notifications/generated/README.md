# Django REST Framework Boilerplate - notifications App

**Auto-generated on:** 2025-11-02 11:15:22

## 📋 Overview

This directory contains auto-generated DRF boilerplate code for the `notifications` app.

### Generated Files

- `__init__.py` - Package initialization
- `serializers.py` - Model serializers
- `filters.py` - FilterSets for filtering
- `views.py` - ViewSets for CRUD operations
- `urls.py` - URL routing configuration
- `README.md` - This documentation

### Models Included

1. **NotificationTemplate**
2. **Notification**
3. **EmailLog**
4. **NotificationPreference**

**Total:** 4 model(s)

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
    'notifications',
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
    path('api/notifications/', include('notifications.generated.urls')),
    # ...
]
```

---

## 📡 API Endpoints

### NotificationTemplate

**Base URL:** `/api/notifications/notification-template/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/notifications/notification-template/` | List all NotificationTemplate instances |
| POST | `/api/notifications/notification-template/` | Create a new NotificationTemplate |
| GET | `/api/notifications/notification-template/{id}/` | Retrieve a specific NotificationTemplate |
| PUT | `/api/notifications/notification-template/{id}/` | Update a NotificationTemplate (full) |
| PATCH | `/api/notifications/notification-template/{id}/` | Update a NotificationTemplate (partial) |
| DELETE | `/api/notifications/notification-template/{id}/` | Delete a NotificationTemplate |

**Search Fields:** name, event_type, channel, email_subject, email_template, inbox_title, inbox_message

**Filterable Fields:** id, name, event_type, channel, email_subject, inbox_title, active, priority, created_at, updated_at

**Ordering Fields:** id, name, event_type, channel, email_subject, inbox_title, active, priority, created_at, updated_at

### Notification

**Base URL:** `/api/notifications/notification/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/notifications/notification/` | List all Notification instances |
| POST | `/api/notifications/notification/` | Create a new Notification |
| GET | `/api/notifications/notification/{id}/` | Retrieve a specific Notification |
| PUT | `/api/notifications/notification/{id}/` | Update a Notification (full) |
| PATCH | `/api/notifications/notification/{id}/` | Update a Notification (partial) |
| DELETE | `/api/notifications/notification/{id}/` | Delete a Notification |

**Search Fields:** title, message, event_type, action_url

**Filterable Fields:** id, recipient, title, event_type, content_type, object_id, priority, action_url, is_read, read_at, is_archived, created_at, expires_at

**Ordering Fields:** id, recipient, title, event_type, content_type, object_id, priority, action_url, is_read, read_at, is_archived, created_at, expires_at

### EmailLog

**Base URL:** `/api/notifications/email-log/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/notifications/email-log/` | List all EmailLog instances |
| POST | `/api/notifications/email-log/` | Create a new EmailLog |
| GET | `/api/notifications/email-log/{id}/` | Retrieve a specific EmailLog |
| PUT | `/api/notifications/email-log/{id}/` | Update a EmailLog (full) |
| PATCH | `/api/notifications/email-log/{id}/` | Update a EmailLog (partial) |
| DELETE | `/api/notifications/email-log/{id}/` | Delete a EmailLog |

**Search Fields:** to_addresses, cc_addresses, bcc_addresses, subject, body, html_body, event_type, status, error_message

**Filterable Fields:** id, subject, content_type, object_id, event_type, template_used, status, created_at, sent_at

**Ordering Fields:** id, subject, content_type, object_id, event_type, template_used, status, created_at, sent_at

### NotificationPreference

**Base URL:** `/api/notifications/notification-preference/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/notifications/notification-preference/` | List all NotificationPreference instances |
| POST | `/api/notifications/notification-preference/` | Create a new NotificationPreference |
| GET | `/api/notifications/notification-preference/{id}/` | Retrieve a specific NotificationPreference |
| PUT | `/api/notifications/notification-preference/{id}/` | Update a NotificationPreference (full) |
| PATCH | `/api/notifications/notification-preference/{id}/` | Update a NotificationPreference (partial) |
| DELETE | `/api/notifications/notification-preference/{id}/` | Delete a NotificationPreference |

**Search Fields:** None

**Filterable Fields:** id, user, email_enabled, inbox_enabled, approval_requests, approval_complete, rejections, status_changes, reminders, daily_digest, weekly_digest, created_at, updated_at

**Ordering Fields:** id, user, email_enabled, inbox_enabled, approval_requests, approval_complete, rejections, status_changes, reminders, daily_digest, weekly_digest, created_at, updated_at

---

## 💻 Usage Examples

### cURL Examples

**List all items:**
```bash
curl -X GET "http://localhost:8000/api/notifications/notification-template/" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

**Create new item:**
```bash
curl -X POST "http://localhost:8000/api/notifications/notification-template/" \
  -H "Authorization: Token YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"field": "value"}'
```

**Retrieve specific item:**
```bash
curl -X GET "http://localhost:8000/api/notifications/notification-template/1/" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

**Update item:**
```bash
curl -X PATCH "http://localhost:8000/api/notifications/notification-template/1/" \
  -H "Authorization: Token YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"field": "new_value"}'
```

**Delete item:**
```bash
curl -X DELETE "http://localhost:8000/api/notifications/notification-template/1/" \
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

### Python Requests Examples

```python
import requests

BASE_URL = "http://localhost:8000/api/notifications/notification-template/"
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
const BASE_URL = 'http://localhost:8000/api/notifications/notification-template/';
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
GET /api/notifications/notification-template/?field=value
GET /api/notifications/notification-template/?field__gt=100
GET /api/notifications/notification-template/?field__contains=text
```

### Searching

Search across searchable fields:

```bash
GET /api/notifications/notification-template/?search=query
```

### Ordering

Order by any ordering field:

```bash
# Ascending order
GET /api/notifications/notification-template/?ordering=field

# Descending order
GET /api/notifications/notification-template/?ordering=-field

# Multiple fields
GET /api/notifications/notification-template/?ordering=-created_at,name
```

### Pagination

```bash
# Page 1
GET /api/notifications/notification-template/?page=1

# Custom page size
GET /api/notifications/notification-template/?page=1&page_size=50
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
**Timestamp:** 2025-11-02 11:15:22
