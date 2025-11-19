#!/usr/bin/env python
"""
Django REST Framework Boilerplate Generator
Automatically generates serializers, filters, views, and URLs for Django models.
"""

import os
import sys
import argparse
import django
from pathlib import Path
from datetime import datetime


def setup_django():
    """Configure Django environment."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'src.settings.development')
    try:
        django.setup()
    except Exception as e:
        print(f"❌ Error setting up Django: {e}")
        print("💡 Make sure you're running this from the project root and DJANGO_SETTINGS_MODULE is correct.")
        sys.exit(1)


def get_all_apps():
    """Get list of all installed Django apps."""
    from django.apps import apps
    return [app.label for app in apps.get_app_configs()]


def list_apps():
    """Display all available Django apps."""
    apps = get_all_apps()
    print("\n" + "=" * 60)
    print("📋 Available Django Apps")
    print("=" * 60)
    for i, app in enumerate(apps, 1):
        print(f"   {i}. {app}")
    print("=" * 60)
    print(f"\n✅ Total: {len(apps)} app(s)")


def get_app_models(app_name):
    """Get all non-abstract models from the specified app."""
    from django.apps import apps
    
    try:
        app_config = apps.get_app_config(app_name)
    except LookupError:
        print(f"\n❌ Error: App '{app_name}' not found!")
        print("\n💡 Available apps:")
        for app in get_all_apps():
            print(f"   • {app}")
        sys.exit(1)
    
    models = []
    for model in app_config.get_models():
        if not model._meta.abstract:
            models.append(model)
    
    return models, app_config


def model_to_kebab_case(name):
    """Convert PascalCase model name to kebab-case URL."""
    import re
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1-\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1-\2', s1).lower()


def get_field_info(model):
    """Extract field information from model."""
    fields = []
    searchable_fields = []
    filterable_fields = []
    ordering_fields = []
    readonly_fields = ['id']
    
    for field in model._meta.fields:
        field_name = field.name
        field_type = field.get_internal_type()
        
        fields.append({'name': field_name, 'type': field_type})
        
        # Searchable fields
        if field_type in ['CharField', 'TextField', 'EmailField', 'URLField', 'SlugField']:
            searchable_fields.append(field_name)
        
        # Filterable fields
        if field_type not in ['TextField', 'ImageField', 'FileField', 'BinaryField', 'JSONField']:
            filterable_fields.append(field_name)
        
        # Ordering fields
        if field_type not in ['TextField', 'ImageField', 'FileField', 'BinaryField', 'JSONField', 'ManyToManyField']:
            ordering_fields.append(field_name)
        
        # Readonly fields
        if field_name in ['created_at', 'updated_at', 'created', 'modified']:
            readonly_fields.append(field_name)
    
    return {
        'fields': fields,
        'searchable': searchable_fields,
        'filterable': filterable_fields,
        'ordering': ordering_fields,
        'readonly': list(set(readonly_fields))
    }


def generate_init_file():
    """Generate __init__.py file."""
    return '''"""
Auto-generated DRF boilerplate
Generated on: {timestamp}
"""
'''.format(timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))


def generate_serializers(models, app_name):
    """Generate serializers.py file."""
    content = '''"""
Auto-generated serializers for {app_name} app
Generated on: {timestamp}
"""

from .models import *
from src.utils import ModelPropertiesMixin



'''.format(
        app_name=app_name,
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    )
    
    for model in models:
        model_name = model.__name__
        field_info = get_field_info(model)
        
        expandable_fields = []
        for field in model._meta.fields:
            field_type = field.get_internal_type()
            if field_type in ['ForeignKey', 'OneToOneField']:
                related_model = field.related_model.__name__
                many = 'False' if field_type == 'OneToOneField' else 'False'
                expandable_fields.append(
                    f"            '{field.name}': ('{app_name}.serializers.{related_model}Serializer', {{'many': {many}}}),"
                )
        
        expandable_str = '\n'.join(expandable_fields) if expandable_fields else ''
        
        content += f'''
class {model_name}Serializer(ModelPropertiesMixin):
    class Meta:
        model = {model_name}
        fields = '__all__'
        properties = []
        '''
        
        if expandable_fields:
            content += f'''
        expandable_fields = {{
{expandable_str}
        }}
'''
        
        content += '\n\n'
    
    return content


def generate_filters(models, app_name):
    """Generate filters.py file."""
    content = '''"""
Auto-generated filters for {app_name} app
Generated on: {timestamp}
"""

from .models import *
from .serializers import *
from src.utils import generate_filter_set

'''.format(
        app_name=app_name,
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    )
    
    for model in models:
        model_name = model.__name__
        content += f'''{model_name}Filter = generate_filter_set({model_name})
'''
    
    return content


def generate_views(models, app_name):
    """Generate views.py file."""
    content = '''"""
Auto-generated views for {app_name} app
Generated on: {timestamp}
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

'''.format(
        app_name=app_name,
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    )
    
    for model in models:
        model_name = model.__name__
        field_info = get_field_info(model)
        
        select_related_fields = []
        for field in model._meta.fields:
            field_type = field.get_internal_type()
            if field_type in ['ForeignKey', 'OneToOneField']:
                select_related_fields.append(field.name)
        
        queryset_method = f'''
    def get_queryset(self):
        queryset = {model_name}.objects.all()'''
        
        for field_name in select_related_fields:
            queryset_method += f'''
        if is_expanded(self.request, '{field_name}'):
            queryset = queryset.select_related('{field_name}') 
'''
        
        queryset_method += '''

        return queryset
'''
        
        content += f'''

class {model_name}ViewSet(viewsets.ModelViewSet):
    """
    API endpoint for {model_name} model
    """
    queryset = {model_name}.objects.all()
    serializer_class = {model_name}Serializer
    permission_classes = [IsAuthenticated]
    filterset_class = {model_name}Filter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']

{queryset_method if select_related_fields else ""}
'''
    
    return content


def generate_urls(models, app_name):
    """Generate urls.py file."""
    content = '''"""
Auto-generated URL configuration for {app_name} app
Generated on: {timestamp}
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import {viewset_imports}


app_name = '{app_name}'

router = DefaultRouter()

# Register viewsets
'''.format(
        app_name=app_name,
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        viewset_imports=', '.join([f"{model.__name__}ViewSet" for model in models])
    )
    
    for model in models:
        model_name = model.__name__
        url_name = model_to_kebab_case(model_name)
        content += f"router.register(r'{url_name}', {model_name}ViewSet, basename='{url_name}')\n"
    
    content += '''
urlpatterns = [
    path('', include(router.urls)),
]
'''
    
    return content


def generate_readme(models, app_name):
    """Generate README.md file."""
    content = f'''# Django REST Framework Boilerplate - {app_name} App

**Auto-generated on:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 📋 Overview

This directory contains auto-generated DRF boilerplate code for the `{app_name}` app.

### Generated Files

- `__init__.py` - Package initialization
- `serializers.py` - Model serializers
- `filters.py` - FilterSets for filtering
- `views.py` - ViewSets for CRUD operations
- `urls.py` - URL routing configuration
- `README.md` - This documentation

### Models Included

'''
    
    for i, model in enumerate(models, 1):
        content += f"{i}. **{model.__name__}**\n"
    
    content += f'''
**Total:** {len(models)} model(s)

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
    '{app_name}',
    # ...
]
```

Configure DRF settings:

```python
REST_FRAMEWORK = {{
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
}}
```

### 3. Add to URLs

In your main `urls.py`:

```python
from django.urls import path, include

urlpatterns = [
    # ...
    path('api/{app_name}/', include('{app_name}.generated.urls')),
    # ...
]
```

---

## 📡 API Endpoints

'''
    
    for model in models:
        model_name = model.__name__
        url_name = model_to_kebab_case(model_name)
        field_info = get_field_info(model)
        
        content += f'''### {model_name}

**Base URL:** `/api/{app_name}/{url_name}/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/{app_name}/{url_name}/` | List all {model_name} instances |
| POST | `/api/{app_name}/{url_name}/` | Create a new {model_name} |
| GET | `/api/{app_name}/{url_name}/{{id}}/` | Retrieve a specific {model_name} |
| PUT | `/api/{app_name}/{url_name}/{{id}}/` | Update a {model_name} (full) |
| PATCH | `/api/{app_name}/{url_name}/{{id}}/` | Update a {model_name} (partial) |
| DELETE | `/api/{app_name}/{url_name}/{{id}}/` | Delete a {model_name} |

**Search Fields:** {', '.join(field_info['searchable']) if field_info['searchable'] else 'None'}

**Filterable Fields:** {', '.join(field_info['filterable']) if field_info['filterable'] else 'None'}

**Ordering Fields:** {', '.join(field_info['ordering']) if field_info['ordering'] else 'None'}

'''
    
    # Add usage examples
    first_model = models[0]
    url_name = model_to_kebab_case(first_model.__name__)
    
    content += f'''---

## 💻 Usage Examples

### cURL Examples

**List all items:**
```bash
curl -X GET "http://localhost:8000/api/{app_name}/{url_name}/" \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

**Create new item:**
```bash
curl -X POST "http://localhost:8000/api/{app_name}/{url_name}/" \\
  -H "Authorization: Token YOUR_TOKEN_HERE" \\
  -H "Content-Type: application/json" \\
  -d '{{"field": "value"}}'
```

**Retrieve specific item:**
```bash
curl -X GET "http://localhost:8000/api/{app_name}/{url_name}/1/" \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

**Update item:**
```bash
curl -X PATCH "http://localhost:8000/api/{app_name}/{url_name}/1/" \\
  -H "Authorization: Token YOUR_TOKEN_HERE" \\
  -H "Content-Type: application/json" \\
  -d '{{"field": "new_value"}}'
```

**Delete item:**
```bash
curl -X DELETE "http://localhost:8000/api/{app_name}/{url_name}/1/" \\
  -H "Authorization: Token YOUR_TOKEN_HERE"
```

### Python Requests Examples

```python
import requests

BASE_URL = "http://localhost:8000/api/{app_name}/{url_name}/"
TOKEN = "YOUR_TOKEN_HERE"
HEADERS = {{"Authorization": f"Token {{TOKEN}}"}}

# List all
response = requests.get(BASE_URL, headers=HEADERS)
print(response.json())

# Create
data = {{"field": "value"}}
response = requests.post(BASE_URL, json=data, headers=HEADERS)
print(response.json())

# Retrieve
response = requests.get(f"{{BASE_URL}}1/", headers=HEADERS)
print(response.json())

# Update
data = {{"field": "new_value"}}
response = requests.patch(f"{{BASE_URL}}1/", json=data, headers=HEADERS)
print(response.json())

# Delete
response = requests.delete(f"{{BASE_URL}}1/", headers=HEADERS)
print(response.status_code)
```

### JavaScript Fetch Examples

```javascript
const BASE_URL = 'http://localhost:8000/api/{app_name}/{url_name}/';
const TOKEN = 'YOUR_TOKEN_HERE';
const HEADERS = {{
  'Authorization': `Token ${{TOKEN}}`,
  'Content-Type': 'application/json'
}};

// List all
fetch(BASE_URL, {{ headers: HEADERS }})
  .then(response => response.json())
  .then(data => console.log(data));

// Create
fetch(BASE_URL, {{
  method: 'POST',
  headers: HEADERS,
  body: JSON.stringify({{ field: 'value' }})
}})
  .then(response => response.json())
  .then(data => console.log(data));

// Retrieve
fetch(`${{BASE_URL}}1/`, {{ headers: HEADERS }})
  .then(response => response.json())
  .then(data => console.log(data));

// Update
fetch(`${{BASE_URL}}1/`, {{
  method: 'PATCH',
  headers: HEADERS,
  body: JSON.stringify({{ field: 'new_value' }})
}})
  .then(response => response.json())
  .then(data => console.log(data));

// Delete
fetch(`${{BASE_URL}}1/`, {{
  method: 'DELETE',
  headers: HEADERS
}})
  .then(response => console.log(response.status));
```

---

## 🔍 Filtering, Searching & Ordering

### Filtering

Filter by any filterable field:

```bash
# Filter examples
GET /api/{app_name}/{url_name}/?field=value
GET /api/{app_name}/{url_name}/?field__gt=100
GET /api/{app_name}/{url_name}/?field__contains=text
```

### Searching

Search across searchable fields:

```bash
GET /api/{app_name}/{url_name}/?search=query
```

### Ordering

Order by any ordering field:

```bash
# Ascending order
GET /api/{app_name}/{url_name}/?ordering=field

# Descending order
GET /api/{app_name}/{url_name}/?ordering=-field

# Multiple fields
GET /api/{app_name}/{url_name}/?ordering=-created_at,name
```

### Pagination

```bash
# Page 1
GET /api/{app_name}/{url_name}/?page=1

# Custom page size
GET /api/{app_name}/{url_name}/?page=1&page_size=50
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
        return Response({{'message': 'Custom action'}})
    
    @action(detail=True, methods=['post'])
    def custom_detail(self, request, pk=None):
        # Custom logic for specific instance
        instance = self.get_object()
        return Response({{'message': f'Action on {{instance}}'}})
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
REST_FRAMEWORK = {{
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',  # For browsable API
    ],
}}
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
**Timestamp:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
'''
    
    return content


def generate_boilerplate(app_name):
    """Main function to generate boilerplate for an app."""
    print("\n" + "=" * 60)
    print("🚀 Django REST Framework Boilerplate Generator")
    print("=" * 60)
    
    # Get models
    models, app_config = get_app_models(app_name)
    
    if not models:
        print(f"\n⚠️  No models found in '{app_name}' app!")
        print("💡 Make sure the app has models defined.")
        sys.exit(0)
    
    # Display info
    app_path = Path(app_config.path)
    print(f"\n📦 App: {app_name}")
    print(f"📁 Path: {app_path}")
    print(f"✅ Found {len(models)} model(s): {', '.join([m.__name__ for m in models])}")
    
    # Create generated directory
    generated_dir = app_path / 'generated'
    generated_dir.mkdir(exist_ok=True)
    print(f"📁 Created directory: {generated_dir}")
    
    # Generate files
    print(f"\n📝 Generating files...")
    
    files_to_generate = {
        '__init__.py': generate_init_file(),
        'serializers.py': generate_serializers(models, app_name),
        'filters.py': generate_filters(models, app_name),
        'views.py': generate_views(models, app_name),
        'urls.py': generate_urls(models, app_name),
        'README.md': generate_readme(models, app_name),
    }
    
    for filename, content in files_to_generate.items():
        file_path = generated_dir / filename
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"   ✅ {filename}")
    
    # Success message
    print(f"\n🎉 Successfully generated boilerplate for '{app_name}'!")
    print(f"📂 Location: {generated_dir}")
    
    print(f"\n📖 Next steps:")
    print(f"   1. Check README.md for integration instructions")
    print(f"   2. Add to URLs: path('api/{app_name}/', include('{app_name}.generated.urls'))")
    print(f"   3. Customize the generated files as needed")
    print("=" * 60 + "\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Generate Django REST Framework boilerplate code for any Django app.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python gen.py core              Generate boilerplate for 'core' app
  python gen.py hr                Generate boilerplate for 'hr' app
  python gen.py --list            List all available Django apps
  python gen.py -l                List all available Django apps
        '''
    )
    
    parser.add_argument(
        'app_name',
        nargs='?',
        help='Name of the Django app to generate boilerplate for'
    )
    
    parser.add_argument(
        '-l', '--list',
        action='store_true',
        help='List all available Django apps'
    )
    
    args = parser.parse_args()
    
    # Setup Django
    setup_django()
    
    # Handle list flag
    if args.list:
        list_apps()
        return
    
    # Check if app name provided
    if not args.app_name:
        print("\n❌ Error: App name is required!")
        print("\n💡 Usage: python gen.py <app_name>")
        print("   Or use: python gen.py --list to see all available apps\n")
        list_apps()
        sys.exit(1)
    
    # Generate boilerplate
    generate_boilerplate(args.app_name)


if __name__ == '__main__':
    main()