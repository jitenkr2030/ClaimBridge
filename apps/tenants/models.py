"""
Tenants app — Multi-tenant SaaS foundation.

Each Tenant is a partner organisation running their own ClaimBridge instance
(or ClaimBridge's own HQ). Every customer-facing model has a tenant_id FK
and is scoped by TenantContextMiddleware + TenantScoped permission.

Tenant resolution:
- API requests: X-Tenant-Slug header OR subdomain (e.g. partner.claimbridge.in)
- Web requests: subdomain (production) or ?tenant=slug query (dev)
- Staff portal: tenant from user.tenant_id
"""
import re
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


SUBDOMAIN_RE = re.compile(r'^([a-z0-9-]+)\.claimbridge\.(in|local)$', re.IGNORECASE)


class TenantStatus(models.TextChoices):
    ACTIVE = 'active', _('Active')
    TRIAL = 'trial', _('Trial')
    SUSPENDED = 'suspended', _('Suspended')
    TERMINATED = 'terminated', _('Terminated')


class TenantManager(models.Manager):
    def get_by_slug(self, slug: str):
        if not slug:
            return None
        return self.filter(slug=slug, status__in=[TenantStatus.ACTIVE, TenantStatus.TRIAL]).first()


class Tenant(models.Model):
    """
    A partner organisation or ClaimBridge's own HQ branch.

    Each tenant has:
    - a unique slug (used in URLs and X-Tenant-Slug header)
    - a primary contact
    - a plan (free/trial/pro/enterprise) driving feature flags
    - a service category scope (which of the 10 divisions they offer)
    - branding overrides
    """

    name = models.CharField(max_length=120)
    legal_name = models.CharField(max_length=200, blank=True)
    slug = models.SlugField(max_length=80, unique=True, db_index=True)
    status = models.CharField(max_length=20, choices=TenantStatus.choices, default=TenantStatus.TRIAL)
    parent_tenant = models.ForeignKey('self', on_delete=models.PROTECT, null=True, blank=True,
                                       related_name='sub_tenants')

    # Contact
    primary_contact_name = models.CharField(max_length=120, blank=True)
    primary_contact_phone = models.CharField(max_length=15, blank=True)
    primary_contact_email = models.EmailField(blank=True)
    address_line1 = models.CharField(max_length=255, blank=True)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=80, blank=True)
    state = models.CharField(max_length=80, blank=True)
    pincode = models.CharField(max_length=10, blank=True)
    gst_number = models.CharField(max_length=20, blank=True)
    pan = models.CharField(max_length=12, blank=True)

    # Plan
    PLAN_CHOICES = [
        ('hq', 'HQ (internal)'),
        ('trial', 'Trial'),
        ('pro', 'Professional'),
        ('enterprise', 'Enterprise'),
    ]
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES, default='trial')
    trial_ends_at = models.DateTimeField(null=True, blank=True)

    # Service scope
    service_categories = models.ManyToManyField('services.ServiceCategory', blank=True,
                                                  related_name='tenants')
    enabled_modules = models.JSONField(default=list, blank=True,
        help_text='List of enabled app modules: ["labour_claims","bank_lien",...]')

    # Branding
    logo = models.ImageField(upload_to='tenant-logos/', null=True, blank=True)
    primary_color = models.CharField(max_length=9, default='#1F4E79')
    support_email = models.EmailField(blank=True)
    support_phone = models.CharField(max_length=15, blank=True)

    # Lifecycle
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    is_internal = models.BooleanField(default=False,
        help_text='True for the ClaimBridge HQ tenant')

    objects = TenantManager()

    class Meta:
        db_table = 'tenants_tenant'
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def is_active_or_trial(self) -> bool:
        return self.status in [TenantStatus.ACTIVE, TenantStatus.TRIAL]

    def has_module(self, module_name: str) -> bool:
        return module_name in (self.enabled_modules or [])

    def can_offer_service(self, service_category_slug: str) -> bool:
        if self.is_internal:
            return True
        return self.service_categories.filter(slug=service_category_slug).exists()


class TenantMembership(models.Model):
    """User × Tenant membership with role override (allows a user to belong to multiple tenants)."""
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='tenant_memberships')
    role_override = models.CharField(max_length=32, blank=True,
        help_text='If set, overrides user.role when this user acts in this tenant context.')
    is_default = models.BooleanField(default=False)
    joined_at = models.DateTimeField(default=timezone.now)
    invited_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='sent_invitations')
    status = models.CharField(max_length=20, default='active',
        choices=[('active', 'Active'), ('invited', 'Invited'), ('revoked', 'Revoked')])

    class Meta:
        db_table = 'tenants_membership'
        unique_together = [('tenant', 'user')]
        indexes = [models.Index(fields=['tenant', 'status'])]
