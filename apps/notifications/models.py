"""
Notifications app — Multi-provider notification dispatcher.

Providers:
- MSG91 (SMS / OTP — India)
- Gupshup (WhatsApp Business API)
- Amazon SES (transactional email)
- Twilio (fallback SMS — international)

All dispatch goes through NotificationDispatcher.dispatch_async which queues
a Celery task that calls the provider-specific adapter. Failures are logged
and retried with exponential backoff.
"""
import enum
from dataclasses import dataclass, field
from typing import Optional
from celery import shared_task
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class NotificationChannel(models.TextChoices):
    SMS = 'sms', _('SMS')
    WHATSAPP = 'whatsapp', _('WhatsApp')
    EMAIL = 'email', _('Email')
    PUSH = 'push', _('Push Notification')
    IN_APP = 'in_app', _('In-App')


class NotificationStatus(models.TextChoices):
    QUEUED = 'queued', _('Queued')
    SENT = 'sent', _('Sent')
    DELIVERED = 'delivered', _('Delivered')
    FAILED = 'failed', _('Failed')
    RETRY = 'retry', _('Retry Scheduled')


@dataclass
class NotificationPayload:
    to: str
    template_id: str
    context: dict = field(default_factory=dict)
    tenant_id: Optional[int] = None
    case_id: Optional[int] = None
    customer_id: Optional[int] = None
    subject: str = ''
    body: str = ''
    channel: Optional[str] = None  # Override default channel for template
    priority: str = 'normal'


class Notification(models.Model):
    """Persistent notification record."""
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.SET_NULL,
                                null=True, blank=True, related_name='notifications')
    channel = models.CharField(max_length=20, choices=NotificationChannel.choices, db_index=True)
    to = models.CharField(max_length=120, db_index=True,
        help_text='Phone for SMS/WhatsApp, email for Email, user_id for Push/In-App')
    template_id = models.CharField(max_length=60)
    subject = models.CharField(max_length=200, blank=True)
    body = models.TextField()
    context = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=NotificationStatus.choices,
                              default=NotificationStatus.QUEUED, db_index=True)
    case = models.ForeignKey('cases.Case', on_delete=models.SET_NULL,
                              null=True, blank=True, related_name='notifications')
    customer = models.ForeignKey('customers.Customer', on_delete=models.SET_NULL,
                                  null=True, blank=True, related_name='notifications')
    user = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                              null=True, blank=True, related_name='notifications')

    provider = models.CharField(max_length=40, blank=True,
        help_text='Which provider actually delivered (msg91 / gupshup / ses / twilio)')
    provider_message_id = models.CharField(max_length=120, blank=True)
    provider_response = models.JSONField(default=dict, blank=True)

    attempts = models.PositiveSmallIntegerField(default=0)
    last_attempt_at = models.DateTimeField(null=True, blank=True)
    next_retry_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(blank=True)

    created_at = models.DateTimeField(default=timezone.now)
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'notifications_notification'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', 'status']),
            models.Index(fields=['channel', 'status', 'next_retry_at']),
            models.Index(fields=['to', 'created_at']),
        ]

    def __str__(self):
        return f'{self.channel} → {self.to}: {self.template_id} [{self.status}]'


class NotificationTemplate(models.Model):
    """Approved message templates (DLT-compliant for SMS/WhatsApp)."""
    code = models.CharField(max_length=60, unique=True,
        help_text='Internal code: otp / case_status_update / doc_ready / payment_due')
    channel = models.CharField(max_length=20, choices=NotificationChannel.choices)
    name = models.CharField(max_length=120)
    subject_template = models.CharField(max_length=200, blank=True)
    body_template = models.TextField()
    dlt_template_id = models.CharField(max_length=40, blank=True,
        help_text='DLT-approved template ID from MSG91 / Gupshup')
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'notifications_template'
        ordering = ['code']

    def render(self, context: dict) -> dict:
        """Render subject + body with context using str.format safely."""
        try:
            subject = self.subject_template.format(**context) if self.subject_template else ''
        except (KeyError, IndexError):
            subject = self.subject_template
        try:
            body = self.body_template.format(**context)
        except (KeyError, IndexError):
            body = self.body_template
        return {'subject': subject, 'body': body}
