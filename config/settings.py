"""
ClaimBridge Django settings.
Multi-tenant SaaS, OTP+JWT auth, self-hosted (Postgres + Redis + Celery + Ollama).
"""
import os
from pathlib import Path
from datetime import timedelta
import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
    DJANGO_SECURE_SSL_REDIRECT=(bool, False),
    DJANGO_SESSION_COOKIE_SECURE=(bool, False),
    DJANGO_CSRF_COOKIE_SECURE=(bool, False),
    DJANGO_SECURE_HSTS_SECONDS=(int, 0),
    MULTI_TENANT_ENABLED=(bool, True),
)
environ.Env.read_env(os.path.join(BASE_DIR, '.env'))

SECRET_KEY = env('DJANGO_SECRET_KEY', default='dev-insecure-key-change-in-production-xxxxxxxxxxx')
DEBUG = env('DJANGO_DEBUG')
ALLOWED_HOSTS = env.list('DJANGO_ALLOWED_HOSTS', default=['localhost', '127.0.0.1'])

# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',

    # 3rd-party
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'django_filters',
    'django_otp',
    'django_otp.plugins.otp_totp',
    'django_otp.plugins.otp_static',
    'django_htmx',
    'drf_spectacular',
    'auditlog',
    'django_celery_beat',
    'django_celery_results',
    'storages',

    # Local — core
    'apps.accounts',
    'apps.tenants',
    'apps.customers',
    'apps.staff',
    'apps.advocates',
    'apps.partners',
    'apps.services',
    'apps.cases',
    'apps.workflows',
    'apps.documents',
    'apps.communications',
    'apps.notifications',
    'apps.billing',
    'apps.payments',
    'apps.recovery',
    'apps.appointments',
    'apps.audit',
    'apps.ai',
    'apps.analytics',
    'apps.support',
    'apps.integrations',
    'apps.chat',
    'apps.agreements',

    # Local — verticals
    'apps.labour_claims',
    'apps.bank_lien',
    'apps.banking_disputes',
    'apps.consumer_claims',
    'apps.insurance_claims',
    'apps.loan_disputes',
    'apps.pension_claims',
    'apps.property_claims',
    'apps.cybercrime',
    'apps.other_claims',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django_otp.middleware.OTPMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'django_htmx.middleware.HtmxMiddleware',
    # Multi-tenant: must run after auth
    'apps.tenants.middleware.TenantContextMiddleware',
    # Audit: must be last
    'auditlog.middleware.AuditlogMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.tenants.middleware.context_processors_tenant_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
DATABASES = {
    'default': env.db_url('DATABASE_URL', default='sqlite:///db.sqlite3'),
}

if DEBUG and 'sqlite' in str(DATABASES['default'].get('ENGINE', '')):
    # Allow faster SQLite testing
    DATABASES['default'].update({'TEST': {'NAME': ':memory:'}})

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = 'accounts.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
     'OPTIONS': {'min_length': 10}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ---------------------------------------------------------------------------
# Internationalisation
# ---------------------------------------------------------------------------
LANGUAGE_CODE = 'en-in'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static / Media
# ---------------------------------------------------------------------------
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage' if not DEBUG else None

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

USE_S3 = env('USE_S3', default=False)
if USE_S3:
    STORAGES = {
        'default': {
            'BACKEND': 'storages.backends.s3.S3Storage',
            'OPTIONS': {
                'access_key': env('AWS_ACCESS_KEY_ID'),
                'secret_key': env('AWS_SECRET_ACCESS_KEY'),
                'bucket_name': env('AWS_STORAGE_BUCKET_NAME'),
                'region_name': env('AWS_S3_REGION_NAME'),
                'endpoint_url': env('AWS_S3_ENDPOINT_URL', default=''),
                'location': 'media',
                'default_acl': 'private',
                'querystring_auth': True,
                'querystring_expire': 3600,
            },
        },
        'staticfiles': {
            'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
        },
    }

# ---------------------------------------------------------------------------
# REST Framework
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 25,
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_THROTTLE_CLASSES': (
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ),
    'DEFAULT_THROTTLE_RATES': {
        'anon': '60/hour',
        'user': '600/hour',
        'otp_request': '5/hour',
    },
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=env.int('JWT_ACCESS_TOKEN_LIFETIME_MINUTES', 60)),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=env.int('JWT_REFRESH_TOKEN_LIFETIME_DAYS', 7)),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

SPECTACULAR_SETTINGS = {
    'TITLE': 'ClaimBridge API',
    'DESCRIPTION': 'India-focused multi-service recovery platform.',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'COMPONENT_SPLIT_REQUEST': True,
}

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
CORS_ALLOWED_ORIGINS = [
    'http://localhost:3000',
    'http://localhost:8081',
    'exp://localhost:8081',
    'http://127.0.0.1:3000',
    'http://127.0.0.1:8081',
]
CORS_ALLOW_CREDENTIALS = True

# ---------------------------------------------------------------------------
# Celery
# ---------------------------------------------------------------------------
CELERY_BROKER_URL = env('CELERY_BROKER_URL', default='redis://redis:6379/1')
CELERY_RESULT_BACKEND = env('CELERY_RESULT_BACKEND', default='redis://redis:6379/2')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TIME_LIMIT = 30 * 60
CELERY_TASK_SOFT_TIME_LIMIT = 25 * 60
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'

# In DEBUG mode, run Celery tasks synchronously (no Redis broker needed for dev/test)
if DEBUG:
    CELERY_TASK_ALWAYS_EAGER = True
    CELERY_TASK_EAGER_PROPAGATES = True
    CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = False

# ---------------------------------------------------------------------------
# OTP
# ---------------------------------------------------------------------------
OTP_LENGTH = env.int('OTP_LENGTH', 6)
OTP_EXPIRY_SECONDS = env.int('OTP_EXPIRY_SECONDS', 300)
OTP_RETRY_LIMIT = 5
OTP_RESEND_COOLDOWN_SECONDS = 60

# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
# Use LocMemCache in DEBUG mode (no Redis needed for dev/testing).
# In production, switch to django_redis with the REDIS_URL env var.
if DEBUG:
    CACHES = {
        'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
                    'LOCATION': 'claimbridge-dev'}
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django_redis.cache.RedisCache',
            'LOCATION': env('REDIS_URL', default='redis://redis:6379/0'),
            'OPTIONS': {'CLIENT_CLASS': 'django_redis.client.DefaultClient'},
            'KEY_PREFIX': 'claimbridge',
        }
    }

# ---------------------------------------------------------------------------
# Provider config (exposed to apps via django.conf.settings)
# ---------------------------------------------------------------------------
MSG91 = {
    'AUTH_KEY': env('MSG91_AUTH_KEY', default=''),
    'SENDER_ID': env('MSG91_SENDER_ID', default='CLMBRG'),
    'TEMPLATE_OTP': env('MSG91_TEMPLATE_ID_OTP', default=''),
    'TEMPLATE_CASE_UPDATE': env('MSG91_TEMPLATE_ID_CASE_UPDATE', default=''),
    'BASE_URL': 'https://control.msg91.com/api/v5',
}

GUPSHUP = {
    'API_KEY': env('GUPSHUP_API_KEY', default=''),
    'APP_NAME': env('GUPSHUP_APP_NAME', default=''),
    'TEMPLATE_OTP': env('GUPSHUP_TEMPLATE_OTP', default=''),
    'TEMPLATE_CASE_UPDATE': env('GUPSHUP_TEMPLATE_CASE_UPDATE', default=''),
    'TEMPLATE_DOC_READY': env('GUPSHUP_TEMPLATE_DOC_READY', default=''),
    'BASE_URL': 'https://api.gupshup.io/sm/api/v1',
}

SES_CONFIG = {
    'ACCESS_KEY_ID': env('SES_ACCESS_KEY_ID', default=''),
    'SECRET_ACCESS_KEY': env('SES_SECRET_ACCESS_KEY', default=''),
    'REGION_NAME': env('SES_REGION_NAME', default='ap-south-1'),
    'FROM_ADDRESS': env('EMAIL_FROM_ADDRESS', default='noreply@claimbridge.in'),
}

TWILIO_CONFIG = {
    'ACCOUNT_SID': env('TWILIO_ACCOUNT_SID', default=''),
    'AUTH_TOKEN': env('TWILIO_AUTH_TOKEN', default=''),
    'FROM_NUMBER': env('TWILIO_FROM_NUMBER', default=''),
}

CASHFREE = {
    'APP_ID': env('CASHFREE_APP_ID', default=''),
    'SECRET_KEY': env('CASHFREE_SECRET_KEY', default=''),
    'ENVIRONMENT': env('CASHFREE_ENVIRONMENT', default='sandbox'),
    'API_VERSION': env('CASHFREE_API_VERSION', default='2023-08-01'),
    'RETURN_URL': env('CASHFREE_RETURN_URL', default=''),
    'NOTIFY_URL': env('CASHFREE_NOTIFY_URL', default=''),
    'BASE_URL': 'https://sandbox.cashfree.com' if env('CASHFREE_ENVIRONMENT', default='sandbox') == 'sandbox' else 'https://api.cashfree.com',
}

OLLAMA = {
    'HOST': env('OLLAMA_HOST', default='http://ollama:11434'),
    'MODEL': env('OLLAMA_MODEL', default='llama3.3:70b'),
    'EMBED_MODEL': env('OLLAMA_EMBED_MODEL', default='nomic-embed-text'),
    'TIMEOUT': env.int('AI_REQUEST_TIMEOUT', 120),
    'MAX_TOKENS': env.int('AI_MAX_TOKENS', 2048),
}

# ---------------------------------------------------------------------------
# Multi-tenant
# ---------------------------------------------------------------------------
MULTI_TENANT_ENABLED = env('MULTI_TENANT_ENABLED', default=True)
DEFAULT_TENANT_SLUG = env('DEFAULT_TENANT_SLUG', default='claimbridge-hq')

# ---------------------------------------------------------------------------
# DPDP Act compliance
# ---------------------------------------------------------------------------
DPDP = {
    'DATA_RETENTION_DAYS': env.int('DPDP_DATA_RETENTION_DAYS', 2555),  # ~7 years
    'CONSENT_VERSION': env('DPDP_CONSENT_VERSION', default='v1.0'),
    'BREACH_NOTIFY_EMAIL': env('DPDP_BREACH_NOTIFY_EMAIL', default='dpo@claimbridge.in'),
}

# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------
SECURE_SSL_REDIRECT = env('DJANGO_SECURE_SSL_REDIRECT')
SESSION_COOKIE_SECURE = env('DJANGO_SESSION_COOKIE_SECURE')
CSRF_COOKIE_SECURE = env('DJANGO_CSRF_COOKIE_SECURE')
SECURE_HSTS_SECONDS = env('DJANGO_SECURE_HSTS_SECONDS')
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = 'DENY'
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

# File upload limits
DATA_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024  # 50 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {'class': 'logging.StreamHandler', 'formatter': 'verbose'},
    },
    'loggers': {
        'django': {'handlers': ['console'], 'level': 'INFO'},
        'apps': {'handlers': ['console'], 'level': 'DEBUG' if DEBUG else 'INFO'},
        'celery': {'handlers': ['console'], 'level': 'INFO'},
    },
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'
