"""Communications app — Templates + WhatsApp/SMS/Email drafts library.

Distinguished from notifications app (which dispatches). Communications app
stores pre-approved message TEMPLATES and draft correspondence (e.g. a draft
legal notice, a draft bank grievance letter) that staff review and send.
"""
from django.db import models
from django.utils import timezone


class CommunicationTemplate(models.Model):
    """Reusable letter / message templates."""
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=60, unique=True)
    template_type = models.CharField(max_length=40, choices=[
        ('demand_notice', 'Demand Notice'),
        ('grievance_letter', 'Grievance Letter'),
        ('bank_representation', 'Bank Representation'),
        ('police_representation', 'Police Representation'),
        ('labour_complaint', 'Labour Complaint'),
        ('consumer_complaint', 'Consumer Complaint'),
        ('advocate_instruction', 'Advocate Instruction Letter'),
        ('customer_letter', 'Customer Letter'),
        ('authority_letter', 'Authority Letter'),
        ('settlement_letter', 'Settlement Letter'),
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('whatsapp', 'WhatsApp Message'),
    ])
    subject_template = models.CharField(max_length=255, blank=True)
    body_template = models.TextField()
    applicable_authorities = models.JSONField(default=list, blank=True,
        help_text='Slugs of authority categories this template suits')
    applicable_service_categories = models.JSONField(default=list, blank=True)
    required_variables = models.JSONField(default=list,
        help_text='List of context variables the template expects')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'communications_template'
        ordering = ['template_type', 'name']


class DraftCorrespondence(models.Model):
    """A specific draft generated for a case (from template or AI draft assistant)."""
    case = models.ForeignKey('cases.Case', on_delete=models.CASCADE, related_name='drafts')
    template = models.ForeignKey(CommunicationTemplate, on_delete=models.SET_NULL,
                                  null=True, blank=True, related_name='drafts')
    recipient = models.CharField(max_length=200,
        help_text='Employer / bank / authority / advocate name')
    recipient_address = models.TextField(blank=True)
    subject = models.CharField(max_length=255, blank=True)
    body = models.TextField()
    context_data = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                                    null=True, blank=True,
                                    related_name='draft_correspondences')
    reviewed_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                     null=True, blank=True,
                                     related_name='reviewed_drafts')
    approved_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                     null=True, blank=True,
                                     related_name='approved_drafts')
    ai_generated = models.BooleanField(default=False)
    ai_request_log = models.ForeignKey('ai.AIRequestLog', on_delete=models.SET_NULL,
                                        null=True, blank=True)
    status = models.CharField(max_length=20, default='draft',
        choices=[('draft', 'Draft'), ('review', 'Under Review'),
                 ('approved', 'Approved'), ('sent', 'Sent'),
                 ('rejected', 'Rejected')])
    sent_at = models.DateTimeField(null=True, blank=True)
    final_document = models.ForeignKey('documents.Document', on_delete=models.SET_NULL,
                                        null=True, blank=True,
                                        related_name='drafts_originating')
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'communications_draft'
        ordering = ['-created_at']
