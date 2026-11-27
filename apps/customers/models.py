"""
Customers app — Customer profile, KYC, consent.

Each Customer belongs to a Tenant and a User (auth). The Customer model
holds KYC, address, and recovery-related aggregates. PII is encrypted
at rest where applicable (bank account numbers, Aadhaar if collected).
"""
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class KycStatus(models.TextChoices):
    NOT_STARTED = 'not_started', _('Not Started')
    PENDING = 'pending', _('Pending Review')
    VERIFIED = 'verified', _('Verified')
    REJECTED = 'rejected', _('Rejected')
    EXPIRED = 'expired', _('Expired')


class Customer(models.Model):
    """Customer profile (separate from auth User)."""
    user = models.OneToOneField('accounts.User', on_delete=models.CASCADE, related_name='customer_profile')
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.PROTECT, related_name='customers')

    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=15, db_index=True)
    email = models.EmailField(blank=True)
    alt_phone = models.CharField(max_length=15, blank=True)

    # Demographics
    date_of_birth = models.DateField(null=True, blank=True)
    GENDER_CHOICES = [('male', 'Male'), ('female', 'Female'), ('other', 'Other'), ('na', 'Prefer not to say')]
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default='na')

    # Address
    address_line1 = models.CharField(max_length=255, blank=True)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=80, blank=True)
    state = models.CharField(max_length=80, blank=True)
    pincode = models.CharField(max_length=10, blank=True)

    # KYC
    kyc_status = models.CharField(max_length=20, choices=KycStatus.choices, default=KycStatus.NOT_STARTED)
    pan_number = models.CharField(max_length=12, blank=True)
    aadhaar_last4 = models.CharField(max_length=4, blank=True,
        help_text='Last 4 digits of Aadhaar only — never store full Aadhaar.')
    kyc_verified_at = models.DateTimeField(null=True, blank=True)
    kyc_verified_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL, null=True, blank=True,
                                          related_name='kyc_verifications')

    # Recovery aggregates
    total_claims_count = models.PositiveIntegerField(default=0)
    total_claim_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_recovered_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    outstanding_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    # Lifecycle
    preferred_language = models.CharField(max_length=10, default='en')
    assigned_case_manager = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='assigned_customers')
    preferred_branch = models.ForeignKey('staff.Branch', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='preferred_customers')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    # Authorised family representative (optional)
    family_representative_name = models.CharField(max_length=120, blank=True)
    family_representative_phone = models.CharField(max_length=15, blank=True)
    family_representative_relation = models.CharField(max_length=40, blank=True)

    class Meta:
        db_table = 'customers_customer'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', 'is_active']),
            models.Index(fields=['phone']),
            models.Index(fields=['assigned_case_manager']),
        ]

    def __str__(self):
        return f'{self.full_name} ({self.phone})'

    def update_aggregates(self):
        """Recompute aggregates from cases. Call after Case changes."""
        from apps.cases.models import Case
        cases = self.cases.all()
        self.total_claims_count = cases.count()
        self.total_claim_amount = sum(c.claimed_amount for c in cases) or 0
        self.total_recovered_amount = sum(c.recovered_amount for c in cases) or 0
        self.outstanding_amount = self.total_claim_amount - self.total_recovered_amount
        self.save(update_fields=['total_claims_count', 'total_claim_amount',
                                 'total_recovered_amount', 'outstanding_amount'])


class CustomerConsent(models.Model):
    """DPDP Act consent record — every consent must be logged."""
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='consents')
    consent_type = models.CharField(max_length=40,
        choices=[
            ('privacy_policy', 'Privacy Policy'),
            ('terms_of_service', 'Terms of Service'),
            ('data_processing', 'Data Processing'),
            ('marketing', 'Marketing Communications'),
            ('case_representation', 'Case Representation Authority'),
            ('document_upload', 'Document Upload'),
            ('recovery_authorisation', 'Recovery Authorisation'),
        ])
    version = models.CharField(max_length=20)
    consented_at = models.DateTimeField(default=timezone.now)
    ip_address = models.GenericIPAddressField()
    user_agent = models.CharField(max_length=255, blank=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'customers_consent'
        ordering = ['-consented_at']
        indexes = [models.Index(fields=['customer', 'consent_type', 'withdrawn_at'])]


class CustomerBankAccount(models.Model):
    """Customer's bank account — used in bank lien / banking dispute cases.
    Bank account number is stored with restricted visibility via custom field-level permission."""
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='bank_accounts')
    bank_name = models.CharField(max_length=120)
    branch_name = models.CharField(max_length=120, blank=True)
    account_number_masked = models.CharField(max_length=20,
        help_text='Masked: XXXXXXXX1234')
    account_number_enc = models.TextField(blank=True,
        help_text='AES-encrypted full account number, for case requirements only')
    ifsc = models.CharField(max_length=15, blank=True)
    account_type = models.CharField(max_length=20, blank=True,
        choices=[('savings', 'Savings'), ('current', 'Current'), ('salary', 'Salary'),
                 ('joint', 'Joint'), ('nre', 'NRE'), ('nro', 'NRO')])
    is_primary = models.BooleanField(default=False)
    is_lien_marked = models.BooleanField(default=False)
    is_frozen = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'customers_bank_account'
        indexes = [models.Index(fields=['customer', 'is_primary'])]

    def set_account_number(self, full_number: str):
        """Encrypt + mask the full account number."""
        from apps.documents.encryption import encrypt_value, mask_account_number
        self.account_number_enc = encrypt_value(full_number)
        self.account_number_masked = mask_account_number(full_number)

    def get_account_number(self) -> str:
        """Decrypt the full account number. Audit-logged at the view level."""
        from apps.documents.encryption import decrypt_value
        return decrypt_value(self.account_number_enc)


class CustomerFeedback(models.Model):
    """Customer feedback / rating per case + per interaction."""
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='feedback')
    case = models.ForeignKey('cases.Case', on_delete=models.CASCADE, related_name='feedback',
                              null=True, blank=True)
    feedback_type = models.CharField(max_length=20,
        choices=[('case_closure', 'Case Closure Feedback'),
                 ('service_quality', 'Service Quality'),
                 ('case_manager_rating', 'Case Manager Rating'),
                 ('complaint', 'Complaint / Escalation'),
                 ('testimonial', 'Testimonial (public-use with consent)')])
    rating = models.PositiveSmallIntegerField(null=True, blank=True,
        help_text='1-5 star rating')
    subject = models.CharField(max_length=200, blank=True)
    body = models.TextField()
    would_recommend = models.BooleanField(null=True, blank=True)
    consent_to_publish = models.BooleanField(default=False,
        help_text='Customer consents to public use as testimonial')
    is_escalated = models.BooleanField(default=False)
    is_resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name='resolved_feedback')
    resolution_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'customers_feedback'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['case', 'feedback_type'])]


class CaseManagerRating(models.Model):
    """Per-case-manager rating — feeds into performance analytics."""
    case_manager = models.ForeignKey('staff.Employee', on_delete=models.CASCADE,
                                      related_name='ratings')
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL,
                                  null=True, blank=True, related_name='given_ratings')
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE,
                                 related_name='manager_rating')
    communication_rating = models.PositiveSmallIntegerField(help_text='1-5')
    responsiveness_rating = models.PositiveSmallIntegerField(help_text='1-5')
    professionalism_rating = models.PositiveSmallIntegerField(help_text='1-5')
    overall_rating = models.PositiveSmallIntegerField(help_text='1-5')
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'customers_case_manager_rating'
