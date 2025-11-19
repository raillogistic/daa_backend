import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(BASE_DIR / 'apps'))

SECRET_KEY = 'django-insecure-h)w5ex8%mvym-cx!07pxk&yrdzzfofh&ddq8fk)61g%+0wy$#m'

from corsheaders.defaults import default_headers
CORS_ALLOW_HEADERS = list(default_headers) + [
    "jwt",  # Allow the `jwt` header
    "cache-control",
    "pragma",
    "if-modified-since",
]

DEBUG = True

ALLOWED_HOSTS = ['*']

CORS_ALLOW_CREDENTIALS = True

CSRF_TRUSTED_ORIGINS = [
    'http://localhost:5173',
    'http://localhost:5174',
    'http://localhost:4173',
    'http://localhost:8080',
    'http://localhost:8888',
    'http://192.168.1.3',
    'http://192.168.1.3:8000',
]

CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173", 
    "http://localhost:5174", 
    "http://localhost:4173",
    "http://localhost:8080",
    "http://localhost:8888",
    "http://192.168.1.3",
    "http://192.168.1.3:8000",
]

# Note: CORS_ALLOW_ALL_ORIGINS cannot be True when CORS_ALLOW_CREDENTIALS is True
# We must explicitly list allowed origins when using credentials
CORS_ALLOW_ALL_ORIGINS = False 

USE_X_FORWARDED_HOST = True
USE_X_FORWARDED_PORT = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'rest_framework_simplejwt',
    'graphene_django',
    'corsheaders',
    'rest_framework',
    'django_filters',
    'num2words',
    'apps.authentication', 
    'apps.core.apps.CoreConfig',
    'apps.notifications', 
    'apps.references',
    'apps.workflow',
    'apps.purchase',
    'apps.products.apps.ProductsConfig',
]


USER_AGENTS_CACHE = 'default'
 
GRAPHENE = {
     'SCHEMA': 'src.schema.schema'
}
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django_session_timeout.middleware.SessionTimeoutMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]



SESSION_EXPIRE_SECONDS = 25200 

SESSION_TIMEOUT_REDIRECT = '/login/'

ROOT_URLCONF = 'src.urls'


TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            os.path.join(BASE_DIR, 'templates'),
            #os.path.join(BASE_DIR, 'billing', 'templates'),

        ],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.template.context_processors.media',
                'django.template.context_processors.static',
                'django.contrib.messages.context_processors.messages',
                'apps.core.context_processors.company_settings',

            ],
            
        },
        
    },
]

WSGI_APPLICATION = 'src.wsgi.application'

DATABASES = {
     'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'purchase_request',
        'HOST': 'localhost',
        'PORT': 5432,
        'USER': 'postgres',
        'PASSWORD': '1813830',
         
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],
    'DEFAULT_PAGINATION_CLASS': 'src.pagination.CustomPageNumberPagination',
    'PAGE_SIZE': 10,
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',
    ],
    # Enable drf-flex-fields settings
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
        'rest_framework.parsers.FormParser',
        'rest_framework.parsers.MultiPartParser',
    ],
}

# drf-flex-fields settings
FLEX_FIELDS = {
    'EXPAND_PARAM': 'expand',
    'OMIT_PARAM': 'omit',
    'FIELDS_PARAM': 'fields',
    'NESTED_DELIMITER': '.',
    'MAX_EXPAND_DEPTH': 4, # Allow nested expansion up to 4 levels deep
}

# Cache settings
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'unique-snowflake',
        'TIMEOUT': 30,  # Reduced to 30 seconds cache timeout for better real-time updates
        'OPTIONS': {
            'MAX_ENTRIES': 1000,  # Limit cache size to prevent memory issues
        }
    }
}


AUTH_USER_MODEL = 'authentication.CustomUser'

LANGUAGE_CODE = 'fr'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_L10N = True

USE_TZ = True




DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# CORS settings
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",  # Vite frontend development server
    "http://localhost:5175",  # Vite frontend development server
    "http://127.0.0.1:5173",  # Alternative for localhost
    "http://127.0.0.1:5175",  # Alternative for localhost
    "http://198.168.1.4",
    "http://41.111.138.26",
    "http://192.168.1.3",
    "http://192.168.1.3:8000",
]

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_METHODS = [
    "DELETE",
    "GET",
    "OPTIONS",
    "PATCH",
    "POST",
    "PUT",
]
CORS_ALLOW_HEADERS = [
    "accept",
    "accept-encoding",
    "authorization",
    "content-type",
    "dnt",
    "origin",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
]

# CSRF settings
CSRF_TRUSTED_ORIGINS = [
    "http://localhost:5175",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://198.168.1.4",
    "http://41.111.138.26",
    "http://192.168.1.3",
    "http://192.168.1.3:8000",
]

CSRF_USE_SESSIONS = False
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_NAME = 'csrftoken'

# Add CSRF exempt for GraphQL if needed
GRAPHQL_CSRF_EXEMPT = True

# Static files settings
STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATICFILES_DIRS = [
    os.path.join(BASE_DIR, 'static'),
]

# Media files settings
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'mediafiles')

# Whitenoise settings
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'


# Email settings
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'mail.rail-logistic.dz'            # cPanel SMTP server
EMAIL_PORT = 465                                # SSL port
EMAIL_USE_SSL = True                            # Use SSL for secure connection
EMAIL_HOST_USER = 'notification@rail-logistic.dz'
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', 'it-2017***')  # Use env var for security
DEFAULT_FROM_EMAIL = 'notification@rail-logistic.dz'