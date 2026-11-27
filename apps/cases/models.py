"""
Cases app — Core case lifecycle engine.

A Case is the central record linking a Customer, a Service category, an
assigned team, documents, communications, hearings, recovery, billing.

Lifecycle: see Workflow model + CaseStatus.
"""
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
import uuid


class CasePriority(models.TextChoices):
    LOW = 'low', _('Low')
    NORMAL = 'normal', _('Normal')
    HIGH = 'high', _('High')
    URGENT = 'urgent', _('Urgent — financial hardship / safety / deadline')


class CaseStatus(models.TextChoices):
    # Stage 0: pre-intake
    NEW_ENQUIRY = 'new_enquiry', _('New Enquiry')
    CUSTOMER_VERIFICATION = 'customer_verification', _('Customer Verification')
    # Stage 1: intake
    CASE_INVESTIGATION = 'case_investigation', _('Case Investigation')
    ELIGIBILITY_ASSESSMENT = 'eligibility_assessment', _('Eligibility Assessment')
    # Stage 2: engagement
    SERVICE_AGREEMENT = 'service_agreement', _('Service Agreement')
    DOCUMENTS_COLLECTED = 'documents_collected', _('Documents Collected')
    CASE_PREPARATION = 'case_preparation', _('Case Preparation')
    # Stage 3: action
    COMPLAINT_SUBMITTED = 'complaint_submitted', _('Complaint / Representation Submitted')
    AUTHORITY_RESPONSE_PENDING = 'authority_response_pending', _('Authority Response Pending')
    FOLLOW_UP = 'follow_up', _('Follow-up & Escalation')
    # Stage 4: outcome
    SETTLED = 'settled', _('Settled')
    RECOVERED = 'recovered', _('Recovered')
    REJECTED = 'rejected', _('Rejected (no merit)')
    WITHDRAWN = 'withdrawn', _('Withdrawn by Customer')
    CLOSED = 'closed', _('Case Closed')


# Status transitions — what statuses can move to what other statuses.
ALLOWED_TRANSITIONS = {
    CaseStatus.NEW_ENQUIRY: [CaseStatus.CUSTOMER_VERIFICATION, CaseStatus.REJECTED, CaseStatus.WITHDRAWN],
    CaseStatus.CUSTOMER_VERIFICATION: [CaseStatus.CASE_INVESTIGATION, CaseStatus.REJECTED, CaseStatus.WITHDRAWN],
    CaseStatus.CASE_INVESTIGATION: [CaseStatus.ELIGIBILITY_ASSESSMENT, CaseStatus.WITHDRAWN],
    CaseStatus.ELIGIBILITY_ASSESSMENT: [CaseStatus.SERVICE_AGREEMENT, CaseStatus.REJECTED],
    CaseStatus.SERVICE_AGREEMENT: [CaseStatus.DOCUMENTS_COLLECTED, CaseStatus.WITHDRAWN],
    CaseStatus.DOCUMENTS_COLLECTED: [CaseStatus.CASE_PREPARATION, CaseStatus.WITHDRAWN],
    CaseStatus.CASE_PREPARATION: [CaseStatus.COMPLAINT_SUBMITTED, CaseStatus.WITHDRAWN],
    CaseStatus.COMPLAINT_SUBMITTED: [CaseStatus.AUTHORITY_RESPONSE_PENDING, CaseStatus.FOLLOW_UP, CaseStatus.SETTLED],
    CaseStatus.AUTHORITY_RESPONSE_PENDING: [CaseStatus.FOLLOW_UP, CaseStatus.SETTLED, CaseStatus.RECOVERED],
    CaseStatus.FOLLOW_UP: [CaseStatus.AUTHORITY_RESPONSE_PENDING, CaseStatus.SETTLED, CaseStatus.RECOVERED, CaseStatus.CLOSED],
    CaseStatus.SETTLED: [CaseStatus.RECOVERED, CaseStatus.CLOSED],
    CaseStatus.RECOVERED: [CaseStatus.CLOSED],
    CaseStatus.REJECTED: [CaseStatus.CLOSED],
    CaseStatus.WITHDRAWN: [CaseStatus.CLOSED],
    CaseStatus.CLOSED: [],
}


class Case(models.Model):
    """Central case record."""

    case_id = models.CharField(max_length=20, unique=True, db_index=True,
        help_text='Human-readable: CB-YYYY-NNNNN')
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.PROTECT, related_name='cases')
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT, related_name='cases')
    service_category = models.ForeignKey('services.ServiceCategory', on_delete=models.PROTECT,
                                          related_name='cases')
    service_subcategory = models.ForeignKey('services.ServiceSubcategory', on_delete=models.SET_NULL,
                                             null=True, blank=True, related_name='cases')
    service_package = models.ForeignKey('services.ServicePackage', on_delete=models.SET_NULL,
                                          null=True, blank=True, related_name='cases')

    title = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=40, choices=CaseStatus.choices,
                              default=CaseStatus.NEW_ENQUIRY, db_index=True)
    priority = models.CharField(max_length=20, choices=CasePriority.choices,
                                 default=CasePriority.NORMAL)

    # Money
    claimed_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    verified_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    disputed_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    settled_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    recovered_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    outstanding_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    # Subject / counter-party
    institution = models.CharField(max_length=200, blank=True,
        help_text='Employer / bank / company / builder / insurer being claimed against')
    institution_branch = models.CharField(max_length=120, blank=True)
    institution_location = models.CharField(max_length=120, blank=True)
    jurisdiction = models.CharField(max_length=120, blank=True)

    # Source
    SOURCE_CHOICES = [
        ('web', 'Website'),
        ('mobile', 'Mobile App'),
        ('partner_referral', 'Partner Referral'),
        ('walk_in', 'Walk-in Branch'),
        ('callback', 'Callback Request'),
        ('voice_complaint', 'Voice Complaint'),
    ]
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='web')
    partner = models.ForeignKey('partners.Partner', on_delete=models.SET_NULL,
                                 null=True, blank=True, related_name='cases')

    # Assignment
    assigned_case_manager = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='managed_cases')
    assigned_investigation_officer = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='investigated_cases')
    assigned_documentation_officer = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='documented_cases')
    assigned_recovery_officer = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='recovered_cases')
    assigned_advocate = models.ForeignKey('advocates.Advocate', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='cases')

    # Branch
    branch = models.ForeignKey('staff.Branch', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='cases')

    # AI flags
    ai_risk_score = models.DecimalField(max_digits=4, decimal_places=2, default=0,
        help_text='0-10 risk score (fraud/inconsistency indicator)')
    ai_priority_score = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    ai_flags = models.JSONField(default=list, blank=True)

    # Dates
    enquiry_date = models.DateTimeField(default=timezone.now)
    registered_at = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    deadline_at = models.DateTimeField(null=True, blank=True,
        help_text='Next legal/external deadline')

    is_escalated = models.BooleanField(default=False)
    escalation_level = models.PositiveSmallIntegerField(default=0)
    is_stalled = models.BooleanField(default=False,
        help_text='Auto-flag: no activity for > threshold days')

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='cases_created')

    class Meta:
        db_table = 'cases_case'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', 'status']),
            models.Index(fields=['customer', 'status']),
            models.Index(fields=['assigned_case_manager', 'status']),
            models.Index(fields=['priority', 'deadline_at']),
            models.Index(fields=['tenant', 'service_category', 'status']),
        ]

    def __str__(self):
        return f'{self.case_id} — {self.title}'

    @classmethod
    def generate_case_id(cls, tenant) -> str:
        """CB-YYYY-NNNNN format. NNNNN is per-tenant per-year sequence."""
        year = timezone.now().year
        prefix = f'CB-{year}-'
        last = cls.objects.filter(case_id__startswith=prefix).order_by('-case_id').first()
        if last:
            seq = int(last.case_id[-5:]) + 1
        else:
            seq = 1
        return f'{prefix}{seq:05d}'

    def can_transition_to(self, new_status) -> bool:
        return new_status in ALLOWED_TRANSITIONS.get(self.status, [])

    def transition_to(self, new_status, actor=None, reason=''):
        if not self.can_transition_to(new_status):
            raise ValueError(f'Invalid transition: {self.status} → {new_status}')
        old = self.status
        self.status = new_status
        # Update milestone timestamps
        now = timezone.now()
        if new_status == CaseStatus.CASE_INVESTIGATION and not self.registered_at:
            self.registered_at = now
        if new_status == CaseStatus.SERVICE_AGREEMENT and not self.accepted_at:
            self.accepted_at = now
        if new_status == CaseStatus.COMPLAINT_SUBMITTED and not self.submitted_at:
            self.submitted_at = now
        if new_status in [CaseStatus.SETTLED, CaseStatus.RECOVERED] and not self.resolved_at:
            self.resolved_at = now
        if new_status == CaseStatus.CLOSED and not self.closed_at:
            self.closed_at = now
        self.save()
        CaseActivity.objects.create(
            case=self, actor=actor,
            action='status_transition',
            description=f'{old} → {new_status}: {reason}',
            metadata={'old_status': old, 'new_status': new_status, 'reason': reason},
        )

    def add_activity(self, actor, action, description='', metadata=None):
        return CaseActivity.objects.create(
            case=self, actor=actor, action=action,
            description=description, metadata=metadata or {},
        )

    def update_financials(self):
        """Recompute outstanding from claim vs recovered."""
        self.outstanding_amount = max(self.claimed_amount - self.recovered_amount, 0)
        self.save(update_fields=['outstanding_amount', 'updated_at'])

    @property
    def is_open(self) -> bool:
        return self.status not in [CaseStatus.CLOSED, CaseStatus.REJECTED, CaseStatus.WITHDRAWN]


class CaseActivity(models.Model):
    """Audit-trail entry for every action on a case."""
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='activities')
    actor = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                              null=True, blank=True, related_name='case_activities')
    action = models.CharField(max_length=60)
    description = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    is_customer_visible = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'cases_activity'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['case', 'created_at'])]


class CaseTask(models.Model):
    """A staff task assigned on a case."""
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='tasks')
    assigned_to = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name='tasks')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    due_at = models.DateTimeField()
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name='completed_tasks')
    is_overdue = models.BooleanField(default=False)
    is_escalated = models.BooleanField(default=False)
    priority = models.CharField(max_length=20, choices=CasePriority.choices, default=CasePriority.NORMAL)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'cases_task'
        ordering = ['due_at']
        indexes = [models.Index(fields=['case', 'completed_at'])]


class CaseCommunication(models.Model):
    """Communication record on a case — customer call, email, WhatsApp, etc."""
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='communications')
    direction = models.CharField(max_length=10, choices=[('incoming', 'Incoming'), ('outgoing', 'Outgoing')])
    channel = models.CharField(max_length=20, choices=[
        ('call', 'Phone Call'), ('sms', 'SMS'), ('whatsapp', 'WhatsApp'),
        ('email', 'Email'), ('in_app', 'In-App Chat'),
        ('postal', 'Postal Letter'), ('in_person', 'In-Person'),
    ])
    counterparty = models.CharField(max_length=120, blank=True,
        help_text='Customer / employer / bank / advocate / authority')
    subject = models.CharField(max_length=200, blank=True)
    body = models.TextField()
    attachments = models.ManyToManyField('documents.Document', blank=True, related_name='communications')
    duration_seconds = models.PositiveIntegerField(default=0)
    handled_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='case_communications')
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'cases_communication'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['case', 'channel', 'created_at'])]


# ---------------------------------------------------------------------------
# P0 additions: Intake checklist, Internal comments, Case transfers, Closure
# ---------------------------------------------------------------------------

class CaseIntakeChecklist(models.Model):
    """Structured intake checklist — one per case. Staff marks each item."""
    case = models.OneToOneField(Case, on_delete=models.CASCADE, related_name='intake_checklist')
    customer_identity_verified = models.BooleanField(default=False,
        help_text='Customer identity verified via OTP + KYC')
    customer_phone_verified = models.BooleanField(default=False)
    customer_email_verified = models.BooleanField(default=False,
        help_text='Optional — leave unchecked if customer has no email')
    case_category_confirmed = models.BooleanField(default=False,
        help_text='Service category reviewed and confirmed correct')
    complaint_description_reviewed = models.BooleanField(default=False)
    claim_amount_verified = models.BooleanField(default=False)
    institution_details_captured = models.BooleanField(default=False)
    jurisdiction_identified = models.BooleanField(default=False)
    supporting_documents_received = models.BooleanField(default=False)
    duplicate_case_check_performed = models.BooleanField(default=False)
    fraud_screening_performed = models.BooleanField(default=False,
        help_text='AI risk assessment or manual fraud screen')
    eligibility_assessment_done = models.BooleanField(default=False)
    service_agreement_prepared = models.BooleanField(default=False)
    customer_authorisation_received = models.BooleanField(default=False)
    case_manager_assigned = models.BooleanField(default=False)
    branch_assigned = models.BooleanField(default=False)

    completed_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                                      null=True, blank=True, related_name='completed_intake_checklists')
    completed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'cases_intake_checklist'

    @property
    def completion_percentage(self) -> float:
        fields = [
            'customer_identity_verified', 'customer_phone_verified',
            'case_category_confirmed', 'complaint_description_reviewed',
            'claim_amount_verified', 'institution_details_captured',
            'jurisdiction_identified', 'supporting_documents_received',
            'duplicate_case_check_performed', 'fraud_screening_performed',
            'eligibility_assessment_done', 'service_agreement_prepared',
            'customer_authorisation_received', 'case_manager_assigned', 'branch_assigned',
        ]
        done = sum(1 for f in fields if getattr(self, f))
        return round(done / len(fields) * 100, 1)


class CaseComment(models.Model):
    """Internal threaded comment on a case. NOT customer-visible by default."""
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                                null=True, blank=True, related_name='case_comments')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True,
                                related_name='replies')
    body = models.TextField()
    is_customer_visible = models.BooleanField(default=False,
        help_text='If True, surfaces in customer timeline')
    is_pinned = models.BooleanField(default=False,
        help_text='Pinned comments appear at top of staff view')
    mentions = models.JSONField(default=list, blank=True,
        help_text='List of user IDs mentioned in the comment')
    attachments = models.ManyToManyField('documents.Document', blank=True, related_name='case_comments')
    edited_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'cases_comment'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['case', 'created_at'])]


class CaseTransfer(models.Model):
    """Case reassignment / transfer record — when staff leave or workload is rebalanced."""
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='transfers')
    from_employee = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                      null=True, blank=True, related_name='transfers_out')
    to_employee = models.ForeignKey('staff.Employee', on_delete=models.PROTECT,
                                     related_name='transfers_in')
    transfer_type = models.CharField(max_length=20,
        choices=[('reassignment', 'Reassignment'),
                 ('workload_balance', 'Workload Balance'),
                 ('staff_leave', 'Staff Leave'),
                 ('staff_exit', 'Staff Exit'),
                 ('specialisation', 'Specialisation Match')])
    reason = models.TextField()
    status = models.CharField(max_length=20, default='pending',
        choices=[('pending', 'Pending Acceptance'), ('accepted', 'Accepted'),
                 ('rejected', 'Rejected'), ('auto_completed', 'Auto-Completed')])
    initiated_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                                      null=True, blank=True, related_name='initiated_transfers')
    accepted_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    case_activities_handover_note = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'cases_transfer'
        ordering = ['-created_at']


class CaseClosureReport(models.Model):
    """Final closure report — required before a case can be marked CLOSED."""
    case = models.OneToOneField(Case, on_delete=models.CASCADE, related_name='closure_report')
    closure_type = models.CharField(max_length=30,
        choices=[('recovered', 'Fully Recovered'),
                 ('partial_recovery', 'Partial Recovery'),
                 ('settled', 'Settled (no recovery but resolved)'),
                 ('rejected', 'Rejected (no merit after investigation)'),
                 ('withdrawn', 'Withdrawn by Customer'),
                 ('unrecoverable', 'Unrecoverable — Legal/Practical Barriers'),
                 ('transferred', 'Transferred to External Authority')])
    summary = models.TextField(
        help_text='Executive summary of what was claimed, what was achieved, and why the case is closing now.')
    recovered_amount_final = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    customer_satisfaction_score = models.PositiveSmallIntegerField(null=True, blank=True,
        help_text='1-5 rating from customer feedback')
    customer_feedback = models.TextField(blank=True)
    lessons_learned = models.TextField(blank=True,
        help_text='Internal note for future similar cases')
    final_documents = models.ManyToManyField('documents.Document', blank=True,
        related_name='closure_reports')
    prepared_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name='prepared_closure_reports')
    approved_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name='approved_closure_reports')
    approved_at = models.DateTimeField(null=True, blank=True)
    customer_notified_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'cases_closure_report'
