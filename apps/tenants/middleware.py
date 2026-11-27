"""
Tenant context middleware + thread-local storage.

Resolves tenant from (in order):
1. X-Tenant-Slug request header (API)
2. Subdomain of host (e.g. partner.claimbridge.in)
3. ?tenant=slug query param (dev only)
4. request.user.tenant (staff logged-in users)
5. settings.DEFAULT_TENANT_SLUG fallback

Stores resolved tenant on request.tenant for downstream views.
"""
import threading
from django.conf import settings
from django.http import Http404
from .models import Tenant

_thread_locals = threading.local()


def get_current_tenant() -> Tenant | None:
    return getattr(_thread_locals, 'tenant', None)


def set_current_tenant(tenant):
    _thread_locals.tenant = tenant


class TenantContextMiddleware:
    """Resolve and stash the current tenant on the request."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.tenant = self._resolve_tenant(request)
        set_current_tenant(request.tenant)
        response = self.get_response(request)
        set_current_tenant(None)
        return response

    def _resolve_tenant(self, request):
        if not settings.MULTI_TENANT_ENABLED:
            return Tenant.objects.filter(slug=settings.DEFAULT_TENANT_SLUG).first()

        # Authenticated staff: use their tenant
        if getattr(request.user, 'is_authenticated', False) and request.user.tenant_id:
            tenant = Tenant.objects.filter(id=request.user.tenant_id).first()
            if tenant and tenant.is_active_or_trial:
                return tenant

        # API: X-Tenant-Slug header
        slug = request.headers.get('X-Tenant-Slug')
        if not slug:
            # Subdomain
            host = request.get_host().split(':')[0]
            parts = host.split('.')
            if len(parts) >= 3 and parts[-2] in ('claimbridge',) and parts[-1] in ('in', 'local'):
                slug = parts[0]
        if not slug and settings.DEBUG:
            slug = request.GET.get('tenant')

        if not slug:
            slug = settings.DEFAULT_TENANT_SLUG

        tenant = Tenant.objects.get_by_slug(slug)
        if not tenant:
            # Fall back to default rather than 404 (so onboarding pages work)
            tenant = Tenant.objects.filter(slug=settings.DEFAULT_TENANT_SLUG).first()
        return tenant


def context_processors_tenant_context(request):
    return {'request_tenant': getattr(request, 'tenant', None)}
