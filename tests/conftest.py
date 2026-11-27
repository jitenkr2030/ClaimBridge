"""Pytest configuration + shared fixtures."""
import os
import django
import pytest
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
os.environ.setdefault('DATABASE_URL', 'sqlite:////tmp/claimbridge_test.db')
django.setup()

# Run Celery tasks synchronously in tests
settings.CELERY_TASK_ALWAYS_EAGER = True
settings.CELERY_TASK_EAGER_PROPAGATES = True
# Skip cache (use locmem)
settings.CACHES = {
    'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}
}
# Use Stub AI provider in tests (no Ollama available)
settings.OLLAMA = {'HOST': '', 'MODEL': 'stub', 'EMBED_MODEL': 'stub', 'TIMEOUT': 5, 'MAX_TOKENS': 100}

from django.test.utils import override_settings
from django.core.management import call_command


@pytest.fixture
def tenant(db):
    from apps.tenants.models import Tenant
    return Tenant.objects.get_or_create(
        slug='claimbridge-hq',
        defaults={'name': 'ClaimBridge HQ', 'plan': 'hq', 'is_internal': True, 'status': 'active'}
    )[0]


@pytest.fixture
def customer_user(db, tenant):
    from apps.accounts.models import User, Role
    user = User.objects.create_user(
        phone='+919999900001', role=Role.CUSTOMER, tenant=tenant, phone_verified=True,
    )
    return user


@pytest.fixture
def customer_profile(customer_user, tenant):
    from apps.customers.models import Customer
    cust = Customer.objects.create(
        user=customer_user, tenant=tenant,
        full_name='Test Customer', phone='+919999900001', email='test@example.com',
    )
    return cust


@pytest.fixture
def staff_user(db, tenant):
    from apps.accounts.models import User, Role
    user = User.objects.create_user(
        phone='+919999900002', role=Role.CASE_MANAGER, tenant=tenant, phone_verified=True,
        is_staff=True,
    )
    return user


@pytest.fixture
def seed_data(db):
    """Run the seed command."""
    call_command('seed_initial_data', verbosity=0)
