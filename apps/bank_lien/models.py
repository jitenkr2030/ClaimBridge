"""
Bank Lien, Hold & Account Freeze Resolution — Division 02 (flagship).

CRITICAL DATA MODEL DISTINCTIONS:
1. LIEN — specific amount held on an account. Customer can transact up to
   (balance - lien_amount). E.g. ₹80,000 balance, ₹15,000 lien => ₹65,000 usable.
2. PARTIAL FREEZE / DEBIT HOLD — certain debit transactions blocked.
3. FULL DEBIT FREEZE — no debits allowed at all. Credits may still arrive.
4. ACCOUNT OPERATION RESTORATION — full restoration after case resolution.

Per MHA SOP (2 Jan 2026) and CFCFRMS framework: ClaimBridge must identify the
ACTUAL issuing authority (state police cyber cell, bank fraud dept, court, etc.).
I4C itself does NOT freeze accounts — it coordinates. So IssuingAuthority is
a separate model tracking the actual entity, not "I4C".

Case flow:
1. Customer submits case with bank statement + freeze/lien notice (if any)
2. Investigation officer identifies the actual issuing authority
3. Customer's bank account is recorded with frozen/lien amount
4. Bank nodal officer is engaged via bank grievance
5. Cybercrime grievance filed on NCRP/CFCFRMS portal (reference tracked)
6. Investigating officer engaged with evidence of innocent transaction
7. Bank representation prepared + submitted
8. Police representation prepared + submitted (via advocate if needed)
9. Court application filed via advocate (Magistrate under CrPC 451/457) if required
10. Lien release / partial release / full restoration tracked
11. Closure documentation archived
"""
from decimal import Decimal
from django.db import models
from django.utils import timezone


class RestrictionType(models.TextChoices):
    LIEN = 'lien', 'Lien (specific amount held)'
    PARTIAL_LIEN = 'partial_lien', 'Partial Lien'
    DEBIT_HOLD = 'debit_hold', 'Debit Hold (some debits blocked)'
    FULL_DEBIT_FREEZE = 'full_debit_freeze', 'Full Debit Freeze (no debits allowed)'
    ACCOUNT_OPERATION_RESTORATION_PENDING = 'restoration_pending', 'Restoration Pending'
    UNKNOWN = 'unknown', 'Unknown restriction (needs investigation)'


class BankLienCaseDetail(models.Model):
    """Bank lien/freeze case extension. One-to-one with Case."""
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE,
                                 related_name='bank_lien_detail')
    customer_bank_account = models.ForeignKey('customers.CustomerBankAccount',
        on_delete=models.PROTECT, related_name='lien_cases')

    # Restriction details
    restriction_type = models.CharField(max_length=30, choices=RestrictionType.choices,
                                         default=RestrictionType.UNKNOWN)
    restriction_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0,
        help_text='Amount held by lien (0 for full freeze)')
    account_balance_at_restriction = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    available_balance_after_restriction = models.DecimalField(max_digits=14, decimal_places=2,
        default=0, help_text='Balance - lien_amount (computed)')
    restriction_start_date = models.DateField(null=True, blank=True)
    restriction_notice_date = models.DateField(null=True, blank=True)
    bank_reference_number = models.CharField(max_length=80, blank=True,
        help_text='Bank email/SMS reference for the freeze/lien')

    # Actual issuing authority (NEVER "I4C" — identify the actual entity per MHA SOP)
    issuing_authority_type = models.CharField(max_length=40,
        choices=[('state_police_cyber_cell', 'State Police Cyber Cell'),
                 ('district_police', 'District Police'),
                 ('bank_fraud_dept', 'Bank Fraud/Nodal Department'),
                 ('court_magistrate', 'Court Magistrate'),
                 ('enforcement_directorate', 'Enforcement Directorate'),
                 ('cfcfrms', 'CFCFRMS (coordination only)'),
                 ('other', 'Other Authority')],
        blank=True)
    issuing_authority_name = models.CharField(max_length=200, blank=True)
    issuing_authority_jurisdiction = models.CharField(max_length=120, blank=True)
    issuing_authority_reference = models.CharField(max_length=80, blank=True,
        help_text='Reference / FIR number / complaint number from issuing authority')

    # Investigation status
    unknown_complaint_reference = models.BooleanField(default=False,
        help_text='True if customer does not know the source complaint')
    investigation_status = models.CharField(max_length=30, default='pending',
        choices=[('pending', 'Pending — need to identify authority'),
                 ('identified', 'Authority Identified'),
                 ('contacted', 'Authority Contacted'),
                 ('representation_filed', 'Representation Filed'),
                 ('hearing_scheduled', 'Hearing Scheduled'),
                 ('court_application_filed', 'Court Application Filed (Sec 451/457 CrPC)'),
                 ('released', 'Lien Released / Account Restored'),
                 ('rejected', 'Representation Rejected')])

    # Customer's transaction context
    disputed_transactions = models.JSONField(default=list, blank=True,
        help_text='List of disputed transactions: [{date, amount, counterparty, utr, explanation}]')
    transaction_source_verified = models.BooleanField(default=False)
    source_of_funds_documented = models.BooleanField(default=False)
    is_innocent_transaction = models.BooleanField(default=False,
        help_text='Investigation officer confirms transactions appear innocent')

    # Bank engagement
    bank_nodal_engaged = models.BooleanField(default=False)
    bank_grievance_filed = models.BooleanField(default=False)
    bank_grievance_reference = models.CharField(max_length=80, blank=True)
    bank_grievance_filed_at = models.DateTimeField(null=True, blank=True)
    bank_escalation_level = models.PositiveSmallIntegerField(default=0,
        help_text='0 = branch, 1 = nodal, 2 = banking ombudsman')

    # Cybercrime portal
    ncrp_complaint_filed = models.BooleanField(default=False)
    ncrp_complaint_reference = models.CharField(max_length=80, blank=True,
        help_text='NCRP portal complaint number')

    # Police engagement
    police_representation_filed = models.BooleanField(default=False)
    police_representation_date = models.DateField(null=True, blank=True)

    # Court engagement
    court_application_filed = models.BooleanField(default=False)
    court_case_number = models.CharField(max_length=80, blank=True)
    court_section_invoked = models.CharField(max_length=80, blank=True,
        help_text='e.g. CrPC 451 (interim custody) or 457 (restoration)')
    magistrate_court_name = models.CharField(max_length=120, blank=True)
    next_hearing_date = models.DateField(null=True, blank=True)

    # Resolution tracking
    release_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0,
        help_text='Amount released (0 if full restoration)')
    release_date = models.DateField(null=True, blank=True)
    is_full_restoration = models.BooleanField(default=False)
    closure_evidence_document = models.ForeignKey('documents.Document', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='lien_cases_closed')
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'bank_lien_detail'
        indexes = [
            models.Index(fields=['restriction_type', 'investigation_status']),
            models.Index(fields=['issuing_authority_type']),
            models.Index(fields=['ncrp_complaint_reference']),
        ]

    def save(self, *args, **kwargs):
        # Compute available balance
        if self.restriction_type == RestrictionType.LIEN or self.restriction_type == RestrictionType.PARTIAL_LIEN:
            self.available_balance_after_restriction = max(
                self.account_balance_at_restriction - self.restriction_amount,
                Decimal('0')
            )
        elif self.restriction_type == RestrictionType.FULL_DEBIT_FREEZE:
            self.available_balance_after_restriction = Decimal('0')
        else:
            self.available_balance_after_restriction = self.account_balance_at_restriction
        super().save(*args, **kwargs)


class LienTransaction(models.Model):
    """A disputed transaction that triggered the lien/freeze — for evidence mapping."""
    lien_case = models.ForeignKey(BankLienCaseDetail, on_delete=models.CASCADE,
                                   related_name='transactions')
    transaction_date = models.DateField()
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    direction = models.CharField(max_length=10, choices=[('credit', 'Credit'), ('debit', 'Debit')])
    counterparty_name = models.CharField(max_length=200, blank=True)
    counterparty_account = models.CharField(max_length=30, blank=True)
    counterparty_upi_id = models.CharField(max_length=80, blank=True)
    utr_rrn = models.CharField(max_length=30, blank=True, help_text='UTR / RRN reference')
    channel = models.CharField(max_length=20, choices=[
        ('upi', 'UPI'), ('imps', 'IMPS'), ('neft', 'NEFT'), ('rtgs', 'RTGS'),
        ('cheque', 'Cheque'), ('cash', 'Cash Deposit'), ('other', 'Other')
    ])
    customer_explanation = models.TextField(blank=True,
        help_text='Customer explanation for this transaction')
    evidence_documents = models.ManyToManyField('documents.Document', blank=True,
        related_name='lien_transactions')
    is_explained = models.BooleanField(default=False)
    is_suspicious = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'bank_lien_transaction'
        ordering = ['transaction_date']


class IssuingAuthority(models.Model):
    """Directory / record of the actual authority that issued the lien/freeze (per MHA SOP)."""
    name = models.CharField(max_length=200)
    authority_type = models.CharField(max_length=40,
        choices=[('state_police_cyber_cell', 'State Police Cyber Cell'),
                 ('district_police', 'District Police'),
                 ('bank_fraud_dept', 'Bank Fraud/Nodal Department'),
                 ('court_magistrate', 'Court Magistrate'),
                 ('enforcement_directorate', 'Enforcement Directorate'),
                 ('other', 'Other Authority')])
    state = models.CharField(max_length=80, blank=True)
    city = models.CharField(max_length=80, blank=True)
    contact_phone = models.CharField(max_length=15, blank=True)
    contact_email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    nodal_officer_name = models.CharField(max_length=120, blank=True)
    fir_template_url = models.URLField(blank=True)
    representation_template_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'bank_lien_authority'
        ordering = ['authority_type', 'state', 'name']
