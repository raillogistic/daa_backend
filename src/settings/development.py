"""
Development settings for the Django project.
These settings are used during local development.
"""
from .base import *

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ['*']

# CORS settings for development
# Note: CORS_ALLOW_ALL_ORIGINS cannot be True when CORS_ALLOW_CREDENTIALS is True
# We must explicitly list allowed origins when using credentials
CORS_ALLOW_ALL_ORIGINS = False

# Development CORS origins
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:4173",
    "http://localhost:8080",
    "http://localhost:8888",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:4173",
    "http://127.0.0.1:8080",
    "http://127.0.0.1:8888",
    "http://192.168.1.3",
    "http://192.168.1.3:8000",
]

# CSRF settings for development
CSRF_TRUSTED_ORIGINS = [
    'http://localhost:5173',
    'http://localhost:5174',
    'http://localhost:4173',
    'http://localhost:8080',
    'http://localhost:8888',
    'http://127.0.0.1:5173',
    'http://127.0.0.1:5174',
    'http://127.0.0.1:4173',
    'http://127.0.0.1:8080',
    'http://127.0.0.1:8888',
    'http://192.168.1.3',
    'http://192.168.1.3:8000',
]

# Development database (uses defaults from base.py or environment variables)
# Can be overridden with environment variables if needed

