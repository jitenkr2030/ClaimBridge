"""Support app — Customer support tickets + callback requests + FAQs."""
from django.db import models
from django.utils import timezone


class CallbackRequest(models.Model):
    """Customer requests a phone callback."""
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, related_name='callback_requests')
    customer_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=15, db_index=True)
    preferred_time = models.DateTimeField()
    topic = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    is_scheduled = models.BooleanField(default=False)
    scheduled_at = models.DateTimeField(null=True, blank=True)
    handled_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='callbacks')
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'support_callback'
        ordering = ['-created_at']


class SupportTicket(models.Model):
    """Customer service issue / escalation outside a specific case."""
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, related_name='support_tickets')
    customer = models.ForeignKey('customers.Customer', on_delete=models.SET_NULL,
                                  null=True, blank=True, related_name='support_tickets')
    subject = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=20, default='open',
        choices=[('open', 'Open'), ('in_progress', 'In Progress'),
                 ('resolved', 'Resolved'), ('closed', 'Closed')])
    priority = models.CharField(max_length=20, default='normal',
        choices=[('low', 'Low'), ('normal', 'Normal'), ('high', 'High'), ('urgent', 'Urgent')])
    assigned_to = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name='support_tickets')
    resolution_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'support_ticket'
        ordering = ['-created_at']


class FaqArticle(models.Model):
    """Public FAQ / knowledge base article for website visitors."""
    question = models.CharField(max_length=255)
    slug = models.SlugField(max_length=200, unique=True)
    answer = models.TextField()
    category = models.CharField(max_length=80, default='general')
    is_published = models.BooleanField(default=True)
    views = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'support_faq'
        ordering = ['category', 'question']
