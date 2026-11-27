"""
Partners app — External partner network (labour consultants, CAs, NGOs, etc.).
"""
from django.db import models
from django.utils import timezone


class PartnerType(models.TextChoices):
    LABOUR_CONSULTANT = 'labour_consultant', 'Labour Consultant'
    CHARTERED_ACCOUNTANT = 'ca', 'Chartered Accountant'
    CONSUMER_ASSISTANCE = 'consumer_assistance', 'Consumer Assistance Professional'
    NGO = 'ngo', 'NGO / Worker Support Org'
    BANKING_GRIEVANCE_SPECIALIST = 'banking_specialist', 'Banking Grievance Specialist'
    DOCUMENT_VERIFICATION = 'doc_verification', 'Document Verification Partner'
    OTHER = 'other', 'Other'


class Partner(models.Model):
    user = models.OneToOneField('accounts.User', on_delete=models.CASCADE, related_name='partner_profile',
                                 null=True, blank=True)
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.PROTECT, related_name='partners')
    partner_type = models.CharField(max_length=40, choices=PartnerType.choices)
    organisation_name = models.CharField(max_length=200)
    contact_name = models.CharField(max_length=120)
    contact_phone = models.CharField(max_length=15)
    contact_email = models.EmailField(blank=True)
    registration_number = models.CharField(max_length=80, blank=True)
    address = models.TextField(blank=True)
    service_areas = models.JSONField(default=list, blank=True,
        help_text='List of service_category slugs this partner handles')
    jurisdictions = models.JSONField(default=list, blank=True,
        help_text='List of state codes where the partner operates')
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0,
        help_text='Referral commission percentage')
    is_active = models.BooleanField(default=True)
    onboarded_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'partners_partner'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['tenant', 'is_active', 'partner_type'])]

    def __str__(self):
        return f'{self.organisation_name} ({self.get_partner_type_display()})'


class PartnerReferral(models.Model):
    """Track a referral from a Partner to a Customer/Customer enquiry."""
    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name='referrals')
    customer = models.ForeignKey('customers.Customer', on_delete=models.SET_NULL,
                                  null=True, blank=True, related_name='referrals')
    case = models.ForeignKey('cases.Case', on_delete=models.SET_NULL,
                              null=True, blank=True, related_name='referrals')
    referral_code = models.CharField(max_length=20, unique=True)
    referral_date = models.DateTimeField(default=timezone.now)
    commission_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    commission_paid = models.BooleanField(default=False)
    commission_paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'partners_referral'
        ordering = ['-referral_date']
