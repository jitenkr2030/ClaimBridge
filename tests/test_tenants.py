"""Tests for tenants app — multi-tenant scoping."""
import pytest
from apps.tenants.models import Tenant, TenantMembership


@pytest.mark.django_db
class TestTenantModel:
    def test_create_tenant(self):
        t = Tenant.objects.create(name='Test Tenant', slug='test-tenant', plan='pro')
        assert t.pk is not None
        assert t.is_active_or_trial

    def test_get_by_slug(self):
        Tenant.objects.create(name='X', slug='x-tenant')
        found = Tenant.objects.get_by_slug('x-tenant')
        assert found is not None
        assert Tenant.objects.get_by_slug('nonexistent') is None

    def test_has_module(self):
        t = Tenant.objects.create(name='Y', slug='y', enabled_modules=['labour_claims'])
        assert t.has_module('labour_claims')
        assert not t.has_module('bank_lien')

    def test_can_offer_service(self, seed_data):
        from apps.services.models import ServiceCategory
        t = Tenant.objects.create(name='Z', slug='z-tenant')
        cat = ServiceCategory.objects.first()
        assert t.is_internal is False
        assert not t.can_offer_service(cat.slug)
        t.service_categories.add(cat)
        assert t.can_offer_service(cat.slug)

    def test_internal_tenant_offers_all(self, seed_data):
        from apps.services.models import ServiceCategory
        t = Tenant.objects.create(name='HQ', slug='hq-test', is_internal=True)
        cat = ServiceCategory.objects.first()
        assert t.can_offer_service(cat.slug)


@pytest.mark.django_db
class TestTenantMembership:
    def test_membership_creation(self, tenant, customer_user):
        m = TenantMembership.objects.create(tenant=tenant, user=customer_user)
        assert m.pk is not None
        assert m.status == 'active'
