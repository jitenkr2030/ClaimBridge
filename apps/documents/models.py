"""
Documents app — Secure document management.

Documents are case-related: KYC, bank statements, payslips, employment
agreements, complaint acknowledgements, police communications, etc.

Access controls:
- Customer can upload their own docs (any case where they're the customer)
- Staff can read docs on cases in their tenant (with role-based detail restrictions)
- Advocate can read only docs on cases where they have a ClientAuthorisation
- Download generates a signed URL with expiry; download is audit-logged
- Some doc types (bank statements) require re-auth to view (transaction confirmation)
"""
import os
import uuid
from django.db import models
from django.utils import timezone
from django.conf import settings


def document_upload_path(instance, filename):
    """Organise by tenant/case/document_type."""
    tenant_slug = instance.tenant.slug if instance.tenant else 'unknown'
    case_id = instance.case.case_id if instance.case else 'uncategorised'
    ext = os.path.splitext(filename)[1]
    return f'docs/{tenant_slug}/{case_id}/{instance.document_type}/{uuid.uuid4().hex}{ext}'


class DocumentType(models.TextChoices):
    # Customer identity
    KYC_AADHAAR = 'kyc_aadhaar', 'KYC — Aadhaar'
    KYC_PAN = 'kyc_pan', 'KYC — PAN'
    KYC_PHOTO = 'kyc_photo', 'KYC — Photo'
    KYC_ADDRESS_PROOF = 'kyc_addr_proof', 'KYC — Address Proof'
    # Employment
    APPOINTMENT_LETTER = 'appointment_letter', 'Appointment Letter'
    SALARY_SLIP = 'salary_slip', 'Salary Slip'
    ATTENDANCE_RECORD = 'attendance', 'Attendance Record'
    EMPLOYMENT_AGREEMENT = 'employment_agreement', 'Employment Agreement'
    TERMINATION_LETTER = 'termination_letter', 'Termination Letter'
    RESIGNATION_LETTER = 'resignation_letter', 'Resignation Letter'
    FULL_FINAL_SETTLEMENT = 'fnf_settlement', 'Full & Final Settlement'
    # Banking
    BANK_STATEMENT = 'bank_statement', 'Bank Statement'
    UPI_TRANSACTION = 'upi_txn', 'UPI Transaction Record'
    LIEN_NOTICE = 'lien_notice', 'Bank Lien / Freeze Notice'
    # Consumer
    INVOICE = 'invoice', 'Invoice / Bill'
    WARRANTY_CARD = 'warranty', 'Warranty Card'
    PRODUCT_PHOTO = 'product_photo', 'Product Photo'
    # Insurance
    INSURANCE_POLICY = 'insurance_policy', 'Insurance Policy'
    CLAIM_FORM = 'claim_form', 'Claim Form'
    # Police / legal
    POLICE_COMPLAINT = 'police_complaint', 'Police Complaint / FIR'
    LEGAL_NOTICE = 'legal_notice', 'Legal Notice'
    COURT_DOCUMENT = 'court_document', 'Court Document'
    # Agreements / authority
    SERVICE_AGREEMENT = 'service_agreement', 'Service Agreement'
    AUTHORISATION_LETTER = 'authorisation_letter', 'Authorisation Letter'
    VAKALATNAMA = 'vakalatnama', 'Vakalatnama'
    # Communications
    BANK_LETTER = 'bank_letter', 'Bank Letter'
    EMPLOYER_LETTER = 'employer_letter', 'Employer Letter'
    AUTHORITY_LETTER = 'authority_letter', 'Authority Letter'
    # Outcome
    SETTLEMENT_LETTER = 'settlement_letter', 'Settlement Letter'
    RECOVERY_CONFIRMATION = 'recovery_confirmation', 'Recovery Confirmation'
    NOC = 'noc', 'No Objection Certificate'
    # Other
    OTHER = 'other', 'Other'
    VOICE_COMPLAINT = 'voice_complaint', 'Voice Complaint Recording'
    PHOTO_EVIDENCE = 'photo_evidence', 'Photo Evidence'
    VIDEO_EVIDENCE = 'video_evidence', 'Video Evidence'


class Document(models.Model):
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.PROTECT, related_name='documents')
    case = models.ForeignKey('cases.Case', on_delete=models.CASCADE,
                              related_name='documents', null=True, blank=True)
    customer = models.ForeignKey('customers.Customer', on_delete=models.CASCADE,
                                  related_name='documents', null=True, blank=True)

    document_type = models.CharField(max_length=40, choices=DocumentType.choices, db_index=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    file = models.FileField(upload_to=document_upload_path, max_length=500)
    file_size = models.PositiveBigIntegerField(default=0)
    mime_type = models.CharField(max_length=100, blank=True)
    file_extension = models.CharField(max_length=10, blank=True)
    checksum_sha256 = models.CharField(max_length=64, blank=True)

    # Visibility / sensitivity
    SENSITIVITY_CHOICES = [
        ('public', 'Public — anyone on case'),
        ('internal', 'Internal — staff only'),
        ('restricted', 'Restricted — case manager + customer only'),
        ('confidential', 'Confidential — case manager + advocate only'),
        ('kyc', 'KYC — verification team only'),
    ]
    sensitivity = models.CharField(max_length=20, choices=SENSITIVITY_CHOICES, default='internal')

    # OCR / AI
    ocr_status = models.CharField(max_length=20, default='pending',
        choices=[('pending', 'Pending'), ('processing', 'Processing'),
                 ('done', 'Done'), ('failed', 'Failed'), ('skipped', 'Skipped')])
    ocr_text = models.TextField(blank=True)
    ocr_data = models.JSONField(default=dict, blank=True)
    ai_summary = models.TextField(blank=True)
    ai_extracted_fields = models.JSONField(default=dict, blank=True)

    # Versions
    version = models.PositiveSmallIntegerField(default=1)
    supersedes = models.ForeignKey('self', on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='superseded_by')

    # Lifecycle
    uploaded_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name='uploaded_documents')
    verified_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name='verified_documents')
    verified_at = models.DateTimeField(null=True, blank=True)
    verification_status = models.CharField(max_length=20, default='pending',
        choices=[('pending', 'Pending'), ('verified', 'Verified'),
                 ('rejected', 'Rejected'), ('needs_resubmission', 'Needs Resubmission')])
    expires_at = models.DateTimeField(null=True, blank=True,
        help_text='Document expiry (e.g. authorisation letter validity)')

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'documents_document'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', 'case', 'document_type']),
            models.Index(fields=['verification_status', 'expires_at']),
            models.Index(fields=['sensitivity']),
        ]

    def __str__(self):
        return f'{self.title} ({self.get_document_type_display()})'

    @property
    def is_expired(self) -> bool:
        return bool(self.expires_at and self.expires_at < timezone.now())


class DocumentAccessLog(models.Model):
    """Audit log for every document view/download."""
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='access_logs')
    user = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                              null=True, blank=True, related_name='document_accesses')
    action = models.CharField(max_length=20, choices=[
        ('view', 'Viewed metadata'), ('download', 'Downloaded file'),
        ('share', 'Shared externally'), ('delete', 'Deleted'),
    ])
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    purpose = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'documents_access_log'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['document', 'created_at'])]
