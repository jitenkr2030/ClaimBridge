"""
Integrations app — Government & institutional directory.

Most Indian government services do NOT have public APIs for case filing.
This app maintains a curated directory of:
- Authority name, official URL, contact, jurisdiction, SLA
- Manual filing procedure guide
- Required document checklist
- Reference to acknowledgement tracking model (Customer-submitted)

Where official APIs exist (e.g. RBI CMS has limited partner access),
this app records the integration status.

Per blueprint note: MHA SOP (2 Jan 2026) clarifies that I4C itself
does NOT freeze accounts — restrictions are imposed by the investigating
agency or bank. So we track the ACTUAL issuing authority, never "I4C".
"""
from django.db import models
from django.utils import timezone


class GovernmentAuthority(models.Model):
    """Directory of official grievance channels."""
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=120, unique=True)
    short_name = models.CharField(max_length=60, blank=True)
    category = models.CharField(max_length=60,
        choices=[
            ('labour', 'Labour Department'),
            ('banking', 'Banking Regulator'),
            ('consumer', 'Consumer Forum'),
            ('insurance', 'Insurance Regulator'),
            ('cybercrime', 'Cybercrime / Police'),
            ('pension', 'Pension / PF'),
            ('rera', 'Real Estate Regulator'),
            ('public', 'Public Authority / CPGRAMS'),
            ('other', 'Other'),
        ])
    jurisdiction = models.CharField(max_length=80, default='india',
        help_text='india / state code / city')
    official_url = models.URLField()
    online_portal_url = models.URLField(blank=True)
    nodal_officer_email = models.EmailField(blank=True)
    nodal_officer_phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    description = models.TextField(blank=True)
    filing_procedure = models.TextField(blank=True,
        help_text='Step-by-step guide for filing a grievance with this authority')
    required_documents = models.JSONField(default=list, blank=True)
    typical_response_days = models.PositiveSmallIntegerField(default=30)
    escalation_authority = models.ForeignKey('self', on_delete=models.SET_NULL,
                                              null=True, blank=True,
                                              related_name='escalates_to')
    api_available = models.BooleanField(default=False)
    api_documentation_url = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'integrations_authority'
        ordering = ['category', 'name']
        indexes = [models.Index(fields=['category', 'jurisdiction', 'is_active'])]


class AuthoritySubmission(models.Model):
    """Record of a complaint/reference submitted to an authority by ClaimBridge on behalf of customer.
    Manual filing recorded here until official API integrations are wired."""
    case = models.ForeignKey('cases.Case', on_delete=models.CASCADE,
                              related_name='authority_submissions')
    authority = models.ForeignKey(GovernmentAuthority, on_delete=models.PROTECT,
                                   related_name='submissions')
    submission_reference = models.CharField(max_length=120,
        help_text='Acknowledgement number from the authority portal')
    submission_date = models.DateField()
    submission_method = models.CharField(max_length=30,
        choices=[('online', 'Online Portal'), ('email', 'Email'),
                 ('post', 'Registered Post'), ('in_person', 'In-Person'),
                 ('api', 'API Integration')])
    acknowledgement_document = models.ForeignKey('documents.Document', on_delete=models.SET_NULL,
                                                   null=True, blank=True,
                                                   related_name='acknowledgements')
    expected_response_date = models.DateField(null=True, blank=True)
    actual_response_date = models.DateField(null=True, blank=True)
    response_summary = models.TextField(blank=True)
    status = models.CharField(max_length=20, default='submitted',
        choices=[('submitted', 'Submitted'), ('acknowledged', 'Acknowledged'),
                 ('under_review', 'Under Review'), ('responded', 'Responded'),
                 ('rejected', 'Rejected'), ('escalated', 'Escalated'),
                 ('resolved', 'Resolved')])
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'integrations_authority_submission'
        ordering = ['-submission_date']
        indexes = [models.Index(fields=['case', 'status'])]
