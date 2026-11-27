"""
Agreements app — Service agreements + digital consents.

DPDP Act + contract law compliant:
- Every case must have a signed ServiceAgreement before any work beyond investigation
- Every consent is logged with version, IP, user-agent, timestamp
- Withdrawals are tracked separately
- Digital signatures are placeholders (eMudhra/DSC integration is P3)
"""
from django.db import models
from django.utils import timezone
from django.conf import settings


class AgreementTemplate(models.Model):
    """Versioned service agreement template per service category."""
    name = models.CharField(max_length=200)
    version = models.CharField(max_length=20, db_index=True)
    service_category = models.ForeignKey('services.ServiceCategory', on_delete=models.CASCADE,
                                          related_name='agreement_templates')
    body_template = models.TextField(
        help_text='Markdown/text template with placeholders: {customer_name}, {case_id}, {amount}, {service_name}, etc.')
    is_active = models.BooleanField(default=True)
    effective_from = models.DateField()
    superseded_by = models.ForeignKey('self', on_delete=models.SET_NULL,
                                       null=True, blank=True, related_name='supersedes')
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'agreements_template'
        ordering = ['-effective_from']
        unique_together = [('service_category', 'version')]


class ServiceAgreement(models.Model):
    """Signed service agreement for a specific case."""
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE,
                                 related_name='service_agreement')
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT,
                                  related_name='service_agreements')
    template = models.ForeignKey(AgreementTemplate, on_delete=models.PROTECT,
                                  related_name='agreements')
    rendered_body = models.TextField(help_text='Final rendered agreement text with customer details filled in.')
    package = models.ForeignKey('services.ServicePackage', on_delete=models.SET_NULL,
                                 null=True, blank=True, related_name='agreements')
    fee_amount_agreed = models.DecimalField(max_digits=12, decimal_places=2)
    fee_model = models.CharField(max_length=20,
        choices=[('fixed', 'Fixed'), ('milestone', 'Milestone'),
                 ('consultation', 'Consultation'), ('success', 'Success-linked (compliance-checked)')])
    milestones = models.JSONField(default=list, blank=True,
        help_text='[{label, amount, due_event}] for milestone-based')

    status = models.CharField(max_length=20, default='draft',
        choices=[('draft', 'Draft'), ('sent', 'Sent to Customer'),
                 ('signed', 'Signed by Customer'), ('active', 'Active'),
                 ('completed', 'Completed'), ('withdrawn', 'Withdrawn'),
                 ('expired', 'Expired')])
    customer_signed_at = models.DateTimeField(null=True, blank=True)
    customer_signed_ip = models.GenericIPAddressField(null=True, blank=True)
    customer_signed_user_agent = models.CharField(max_length=255, blank=True)
    customer_signature_method = models.CharField(max_length=20, blank=True,
        choices=[('otp', 'OTP-verified'), ('aadhaar_otp', 'Aadhaar eSign'),
                 ('dsc', 'Digital Signature Certificate'), ('wet', 'Wet Signature Scan')])

    staff_prepared_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                           null=True, blank=True, related_name='prepared_agreements')
    staff_approved_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                           null=True, blank=True, related_name='approved_agreements')
    approved_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    withdrawal_reason = models.TextField(blank=True)
    signed_document = models.ForeignKey('documents.Document', on_delete=models.SET_NULL,
                                         null=True, blank=True, related_name='signed_agreements')
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'agreements_service_agreement'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['status', 'customer'])]

    def sign(self, *, ip: str, user_agent: str, method: str = 'otp'):
        """Customer signs the agreement."""
        self.status = 'signed'
        self.customer_signed_at = timezone.now()
        self.customer_signed_ip = ip
        self.customer_signed_user_agent = user_agent[:255]
        self.customer_signature_method = method
        self.save()
        # Auto-create consent record
        DigitalConsent.objects.create(
            customer=self.customer,
            consent_type='case_representation',
            version=settings.DPDP['CONSENT_VERSION'],
            ip_address=ip,
            user_agent=user_agent,
            agreement=self,
            case=self.case,
        )


class DigitalConsent(models.Model):
    """DPDP Act consent record — every consent logged immutably."""
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT,
                                  related_name='digital_consents')
    consent_type = models.CharField(max_length=40,
        choices=[('privacy_policy', 'Privacy Policy'),
                 ('terms_of_service', 'Terms of Service'),
                 ('data_processing', 'Data Processing'),
                 ('marketing', 'Marketing Communications'),
                 ('case_representation', 'Case Representation Authority'),
                 ('document_upload', 'Document Upload'),
                 ('recovery_authorisation', 'Recovery Authorisation'),
                 ('advocate_engagement', 'Advocate Engagement'),
                 ('data_sharing_authority', 'Data Sharing with Authority')])
    version = models.CharField(max_length=20)
    consented_at = models.DateTimeField(default=timezone.now)
    ip_address = models.GenericIPAddressField()
    user_agent = models.CharField(max_length=255, blank=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    withdrawal_reason = models.TextField(blank=True)
    agreement = models.ForeignKey(ServiceAgreement, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='consents')
    case = models.ForeignKey('cases.Case', on_delete=models.SET_NULL,
                              null=True, blank=True, related_name='consents')

    class Meta:
        db_table = 'agreements_consent'
        ordering = ['-consented_at']
        indexes = [models.Index(fields=['customer', 'consent_type', 'withdrawn_at'])]

    @property
    def is_active(self) -> bool:
        return self.withdrawn_at is None

    def withdraw(self, reason: str = ''):
        self.withdrawn_at = timezone.now()
        self.withdrawal_reason = reason
        self.save()
