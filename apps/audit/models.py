"""
Audit app — Audit logs + DPDP Act compliance helpers.

Uses django-auditlog for model-level change tracking; this app adds:
- High-level business action log (case created, status changed, document viewed)
- DPDP consent tracking + withdrawal + deletion requests
- Data breach reporting workflow
- Data retention enforcement (celery beat task)
"""
import uuid
from django.db import models
from django.utils import timezone


class AuditAction(models.Model):
    """High-level business action log (one row per significant event)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.SET_NULL,
                                null=True, blank=True, related_name='audit_actions')
    actor = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                               null=True, blank=True, related_name='audit_actions')
    action = models.CharField(max_length=80, db_index=True)
    target_type = models.CharField(max_length=60, blank=True,
        help_text='Model name e.g. "Case"')
    target_id = models.CharField(max_length=40, blank=True)
    description = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = 'audit_action'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', 'action', 'created_at']),
            models.Index(fields=['target_type', 'target_id']),
        ]

    def __str__(self):
        return f'{self.action} @ {self.created_at}'


class DataSubjectRequest(models.Model):
    """DPDP Act data subject requests — access, correction, deletion, withdrawal."""
    REQUEST_TYPES = [
        ('access', 'Data Access Request'),
        ('correction', 'Data Correction Request'),
        ('deletion', 'Data Deletion Request'),
        ('withdraw_consent', 'Consent Withdrawal'),
        ('portability', 'Data Portability Request'),
    ]
    STATUS_CHOICES = [
        ('received', 'Received'),
        ('verifying', 'Verifying Identity'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('rejected', 'Rejected — Legal Hold'),
    ]
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT,
                                  related_name='data_subject_requests')
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE,
                                related_name='data_subject_requests')
    request_type = models.CharField(max_length=30, choices=REQUEST_TYPES)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='received')
    received_at = models.DateTimeField(default=timezone.now)
    deadline_at = models.DateTimeField(
        help_text='DPDP requires response within 30 days of receipt'
    )
    handled_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
                                    null=True, blank=True,
                                    related_name='handled_data_requests')
    completed_at = models.DateTimeField(null=True, blank=True)
    completion_notes = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)

    class Meta:
        db_table = 'audit_data_subject_request'
        ordering = ['-received_at']


class DataBreachReport(models.Model):
    """DPDP Act data breach reporting workflow — must notify DPB within 72 hours."""
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE,
                                related_name='breach_reports')
    reported_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                                    null=True, blank=True)
    breach_detected_at = models.DateTimeField()
    description = models.TextField()
    affected_customers_count = models.PositiveIntegerField(default=0)
    affected_data_categories = models.JSONField(default=list)
    severity = models.CharField(max_length=20, choices=[
        ('low', 'Low'), ('medium', 'Medium'), ('high', 'High'), ('critical', 'Critical')
    ], default='medium')
    contained_at = models.DateTimeField(null=True, blank=True)
    dpb_notified_at = models.DateTimeField(null=True, blank=True,
        help_text='Date notified to Data Protection Board')
    affected_customers_notified_at = models.DateTimeField(null=True, blank=True)
    remediation_actions = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'audit_breach_report'
        ordering = ['-created_at']


def audit_log(actor=None, action: str = '', target=None, description: str = '',
              metadata: dict = None, ip: str = '', ua: str = '', tenant=None) -> AuditAction:
    """Convenience function to write an audit entry."""
    target_type = target.__class__.__name__ if target else ''
    target_id = str(getattr(target, 'id', '') or '')
    if tenant is None and hasattr(target, 'tenant_id') and target.tenant_id:
        tenant_id = target.tenant_id
    else:
        tenant_id = tenant.id if tenant else None
    return AuditAction.objects.create(
        tenant_id=tenant_id, actor=actor, action=action,
        target_type=target_type, target_id=target_id,
        description=description, metadata=metadata or {},
        ip_address=ip or None, user_agent=ua or '',
    )
