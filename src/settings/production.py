"""
Production settings for the Django project.
These settings are used in deployment/production environments.
"""
from .base import *
import os

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

# SECURITY WARNING: Secret key must be set via environment variable in production!
SECRET_KEY = os.environ.get('SECRET_KEY')
if not SECRET_KEY:
    raise ValueError("SECRET_KEY environment variable must be set in production!")

# Production allowed hosts - must be set via environment variable
ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', '').split(',')
if not ALLOWED_HOSTS or ALLOWED_HOSTS == ['']:
    raise ValueError("ALLOWED_HOSTS environment variable must be set in production!")

# CORS settings for production - only allow specific origins
CORS_ALLOW_ALL_ORIGINS = False

# Production CORS origins - set via environment variable
# Strip quotes and whitespace from origins (handles cases where env vars have quotes)
CORS_ALLOWED_ORIGINS = os.environ.get('CORS_ALLOWED_ORIGINS', '').split(',')
CORS_ALLOWED_ORIGINS = [
    origin.strip().strip('"').strip("'") 
    for origin in CORS_ALLOWED_ORIGINS 
    if origin.strip()
]

# CSRF settings for production
# Strip quotes and whitespace from origins (handles cases where env vars have quotes)
CSRF_TRUSTED_ORIGINS = os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',')
CSRF_TRUSTED_ORIGINS = [
    origin.strip().strip('"').strip("'") 
    for origin in CSRF_TRUSTED_ORIGINS 
    if origin.strip()
]

# Security settings for production
SECURE_SSL_REDIRECT = os.environ.get('SECURE_SSL_REDIRECT', 'False').lower() == 'true'
# Only use secure cookies if HTTPS is enabled (secure cookies don't work over HTTP)
# This allows the app to work over HTTP for internal networks
USE_HTTPS = SECURE_SSL_REDIRECT or os.environ.get('USE_HTTPS', 'False').lower() == 'true'
SESSION_COOKIE_SECURE = USE_HTTPS
CSRF_COOKIE_SECURE = USE_HTTPS
# For cross-origin requests over HTTP, use 'Lax' (can't use 'None' without Secure=True)
# If using HTTPS, can set to 'None' for cross-origin support
SESSION_COOKIE_SAMESITE = 'None' if USE_HTTPS else 'Lax'
CSRF_COOKIE_SAMESITE = 'None' if USE_HTTPS else 'Lax'
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# Production database - must be set via environment variables
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME'),
        'HOST': os.environ.get('DB_HOST'),
        'PORT': os.environ.get('DB_PORT', '5432'),
        'USER': os.environ.get('DB_USER'),
        'PASSWORD': os.environ.get('DB_PASSWORD'),
    }
}

# Validate production database settings
if not all([DATABASES['default']['NAME'], DATABASES['default']['HOST'], 
            DATABASES['default']['USER'], DATABASES['default']['PASSWORD']]):
    raise ValueError("Database configuration must be set via environment variables in production!")

# Production email settings - should use environment variables
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'mail.rail-logistic.dz')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '465'))
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', 'notification@rail-logistic.dz')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD')
if not EMAIL_HOST_PASSWORD:
    raise ValueError("EMAIL_HOST_PASSWORD environment variable must be set in production!")
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'notification@rail-logistic.dz')

# Production cache - Redis
# Using django-redis backend (django-redis package is installed)
REDIS_URL = os.environ.get('REDIS_URL', 'redis://redis:6379/1')
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': REDIS_URL,
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        },
        'KEY_PREFIX': 'purchase_request',
        'TIMEOUT': 300,  # 5 minutes default timeout
    }
}

# Session storage in Redis for better performance
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
SESSION_CACHE_ALIAS = 'default'

