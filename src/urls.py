from django.contrib import admin
from django.conf.urls.static import static
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from graphene_django.views import GraphQLView
from django.conf import settings
from .schema import schema  # Import the schema directly
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_exempt
from django.http import HttpResponse


@ensure_csrf_cookie
def csrf_view(request):
    return HttpResponse("CSRF cookie set")

def health_check(request):
    """Health check endpoint for Docker/Kubernetes"""
    return HttpResponse("OK", status=200)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('csrf/', csrf_view, name='csrf'),
    path('api/health/', health_check, name='health'),
    path('auth/', include('apps.authentication.urls')),
    path('graphql/', csrf_exempt(GraphQLView.as_view(graphiql=True, schema=schema))),
    # Add REST API URLs
    # path('api/', include(router.urls)),
    # Add REST API auth URLs
    path('api-auth/', include('rest_framework.urls')),
    path('api/auth/', include('apps.authentication.urls')),
    
    # Include app-specific REST API URLs
    path('api/authentication/', include('apps.authentication.urls')),
    # Include app-specific REST API URLs
    path('api/core/', include('apps.core.urls')),
    path('api/notifications/', include('apps.notifications.urls')),
    path('api/workflow/', include('apps.workflow.urls')),
    path('api/purchase/', include('apps.purchase.urls')),
    path('api/products/', include('apps.products.urls')),
    path('api/reference/', include('apps.references.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)