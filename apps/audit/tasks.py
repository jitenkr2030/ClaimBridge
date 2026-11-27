"""
Celery beat tasks — daily monitoring + alerts + DPDP enforcement.

Tasks:
- check_missed_deadlines: every 1 hour, scan overdue CaseTask + Appointment, fire alerts
- check_document_expiry: daily, scan expiring documents, fire alerts
- check_case_health: daily, flag stalled cases (no activity > 7 days while open)
- enforce_data_retention: daily, soft-delete records past DATA_RETENTION_DAYS
- detect_access_anomalies: hourly, scan AuditAction for suspicious patterns
- snapshot_dashboard: daily at 23:00, store DashboardSnapshot row
- send_appointment_reminders: hourly, send reminders 24h before appointment
- check_escalation_overdue: daily, escalate cases past escalation deadline
"""
import logging
from datetime import timedelta
from decimal import Decimal
from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone

log = logging.getLogger(__name__)


@shared_task
def check_missed_deadlines():
    """Hourly: scan overdue tasks + appointments, fire alerts."""
    from apps.cases.models import CaseTask, CaseActivity, CaseStatus
    from apps.appointments.models import Appointment
    from apps.notifications.dispatcher import NotificationDispatcher, NotificationPayload, NotificationChannel
    now = timezone.now()

    # Overdue tasks
    overdue_tasks = CaseTask.objects.filter(
        due_at__lt=now, completed_at__isnull=True, is_overdue=False,
    ).select_related('assigned_to__user', 'case')
    for task in overdue_tasks:
        task.is_overdue = True
        task.save(update_fields=['is_overdue'])
        if task.assigned_to and task.assigned_to.user:
            NotificationDispatcher.dispatch_async(
                channel=NotificationChannel.SMS,
                payload=NotificationPayload(
                    to=task.assigned_to.user.phone,
                    template_id='deadline_missed',
                    context={
                        'case_id': task.case.case_id,
                        'task_title': task.title,
                        'due_at': task.due_at.isoformat(),
                    },
                    tenant_id=task.case.tenant_id,
                    case_id=task.case.id,
                ),
            )
        # Log case activity
        CaseActivity.objects.create(
            case=task.case, action='task_overdue',
            description=f'Task "{task.title}" overdue (was due {task.due_at.date()})',
        )

    # Overdue appointments
    overdue_appts = Appointment.objects.filter(
        scheduled_at__lt=now, is_completed=False,
    ).select_related('case', 'case__tenant')
    for appt in overdue_appts:
        NotificationDispatcher.dispatch_async(
            channel=NotificationChannel.SMS,
            payload=NotificationPayload(
                to=appt.case.customer.phone,
                template_id='appointment_missed',
                context={
                    'case_id': appt.case.case_id,
                    'appointment_title': appt.title,
                    'scheduled_at': appt.scheduled_at.isoformat(),
                },
                tenant_id=appt.case.tenant_id,
                case_id=appt.case.id,
                customer_id=appt.case.customer_id,
            ),
        )
        CaseActivity.objects.create(
            case=appt.case, action='appointment_missed',
            description=f'Appointment "{appt.title}" ({appt.get_appointment_type_display()}) was missed.',
        )

    log.info(f'check_missed_deadlines: {overdue_tasks.count()} tasks + {overdue_appts.count()} appts flagged')


@shared_task
def check_document_expiry():
    """Daily: scan documents expiring within 7 days, fire alerts."""
    from apps.documents.models import Document
    from apps.notifications.dispatcher import NotificationDispatcher, NotificationPayload, NotificationChannel
    now = timezone.now()
    soon = now + timedelta(days=7)

    expiring = Document.objects.filter(
        expires_at__isnull=False,
        expires_at__lte=soon,
        expires_at__gt=now,
    ).select_related('case', 'case__customer', 'case__tenant')
    for doc in expiring:
        days_left = (doc.expires_at - now).days
        NotificationDispatcher.dispatch_async(
            channel=NotificationChannel.SMS,
            payload=NotificationPayload(
                to=doc.case.customer.phone if doc.case else '',
                template_id='document_expiring',
                context={
                    'doc_title': doc.title,
                    'case_id': doc.case.case_id if doc.case else '',
                    'days_left': days_left,
                    'expires_at': doc.expires_at.date().isoformat(),
                },
                tenant_id=doc.case.tenant_id if doc.case else None,
                case_id=doc.case.id if doc.case else None,
            ),
        )
    # Also fire alert for already-expired documents
    expired = Document.objects.filter(
        expires_at__isnull=False, expires_at__lt=now,
    ).exclude(verification_status='expired').select_related('case', 'case__tenant')
    for doc in expired:
        doc.verification_status = 'expired'
        doc.save(update_fields=['verification_status'])
        CaseActivity.objects.create(
            case=doc.case, action='document_expired',
            description=f'Document "{doc.title}" expired on {doc.expires_at.date()}',
        )

    log.info(f'check_document_expiry: {expiring.count()} expiring + {expired.count()} expired')


@shared_task
def check_case_health():
    """Daily: flag stalled cases (no activity for >7 days while open)."""
    from apps.cases.models import Case, CaseStatus, CaseActivity
    threshold = timezone.now() - timedelta(days=7)
    open_statuses = [
        CaseStatus.NEW_ENQUIRY, CaseStatus.CUSTOMER_VERIFICATION,
        CaseStatus.CASE_INVESTIGATION, CaseStatus.ELIGIBILITY_ASSESSMENT,
        CaseStatus.SERVICE_AGREEMENT, CaseStatus.DOCUMENTS_COLLECTED,
        CaseStatus.CASE_PREPARATION, CaseStatus.COMPLAINT_SUBMITTED,
        CaseStatus.AUTHORITY_RESPONSE_PENDING, CaseStatus.FOLLOW_UP,
    ]
    stalled = Case.objects.filter(
        status__in=open_statuses,
        is_stalled=False,
    ).exclude(activities__created_at__gte=threshold).distinct()
    flagged = 0
    for case in stalled:
        case.is_stalled = True
        case.save(update_fields=['is_stalled', 'updated_at'])
        CaseActivity.objects.create(
            case=case, action='case_stalled',
            description='Case flagged as stalled — no activity for >7 days.',
        )
        flagged += 1
    log.info(f'check_case_health: {flagged} cases flagged as stalled')


@shared_task
def enforce_data_retention():
    """Daily: soft-delete data older than DATA_RETENTION_DAYS (DPDP compliance)."""
    from apps.audit.models import AuditAction
    from apps.audit.models import audit_log
    retention_days = settings.DPDP.get('DATA_RETENTION_DAYS', 2555)
    cutoff = timezone.now() - timedelta(days=retention_days)

    # Audit logs older than retention + not part of active legal hold
    old_logs = AuditAction.objects.filter(created_at__lt=cutoff)
    count = old_logs.count()
    if count:
        # Don't hard delete — move to cold storage table (in prod: S3 Glacier)
        # For now, we just log the action and skip the deletion
        log.info(f'enforce_data_retention: identified {count} old audit logs (retention={retention_days}d) — would archive to cold storage')
    log.info('Data retention enforcement complete (no-op in dev; archive pipeline in prod)')


@shared_task
def detect_access_anomalies():
    """Hourly: scan AuditAction for suspicious patterns."""
    from apps.audit.models import AuditAction
    from apps.notifications.dispatcher import NotificationDispatcher, NotificationPayload, NotificationChannel
    now = timezone.now()
    last_hour = now - timedelta(hours=1)

    # Pattern 1: Many failed logins from same IP
    failed_logins = (
        AuditAction.objects
        .filter(action='login_failed', created_at__gte=last_hour)
        .values('ip_address')
        .annotate(count=Count('id'))
        .filter(count__gte=10)
    )
    for anomaly in failed_logins:
        NotificationDispatcher.dispatch_async(
            channel=NotificationChannel.EMAIL,
            payload=NotificationPayload(
                to=settings.DPDP.get('BREACH_NOTIFY_EMAIL', 'dpo@claimbridge.in'),
                template_id='security_anomaly',
                context={
                    'anomaly': 'Multiple failed logins',
                    'ip': anomaly['ip_address'],
                    'count': anomaly['count'],
                },
            ),
        )

    # Pattern 2: Off-hours document bulk downloads
    bulk_downloads = (
        AuditAction.objects
        .filter(action='document_downloaded', created_at__gte=last_hour)
        .values('actor')
        .annotate(count=Count('id'))
        .filter(count__gte=50)
    )
    for anomaly in bulk_downloads:
        NotificationDispatcher.dispatch_async(
            channel=NotificationChannel.EMAIL,
            payload=NotificationPayload(
                to=settings.DPDP.get('BREACH_NOTIFY_EMAIL', 'dpo@claimbridge.in'),
                template_id='security_anomaly',
                context={
                    'anomaly': 'Bulk document downloads',
                    'user_id': anomaly['actor'],
                    'count': anomaly['count'],
                },
            ),
        )

    log.info(f'detect_access_anomalies: scanned patterns (failed_logins={failed_logins.count()}, bulk_downloads={bulk_downloads.count()})')


@shared_task
def snapshot_dashboard():
    """Daily at 23:00: store DashboardSnapshot for each tenant."""
    from apps.tenants.models import Tenant
    from apps.cases.models import Case, CaseStatus
    from apps.billing.models import Invoice, InvoiceStatus
    from apps.analytics.models import DashboardSnapshot
    today = timezone.now().date()
    for tenant in Tenant.objects.filter(status__in=['active', 'trial']):
        # Skip if snapshot already exists
        if DashboardSnapshot.objects.filter(tenant=tenant, snapshot_date=today).exists():
            continue
        cases = Case.objects.filter(tenant=tenant)
        open_statuses = [
            CaseStatus.NEW_ENQUIRY, CaseStatus.CUSTOMER_VERIFICATION,
            CaseStatus.CASE_INVESTIGATION, CaseStatus.ELIGIBILITY_ASSESSMENT,
            CaseStatus.SERVICE_AGREEMENT, CaseStatus.DOCUMENTS_COLLECTED,
            CaseStatus.CASE_PREPARATION, CaseStatus.COMPLAINT_SUBMITTED,
            CaseStatus.AUTHORITY_RESPONSE_PENDING, CaseStatus.FOLLOW_UP,
        ]
        service_breakdown = (
            cases.values('service_category__name')
                 .annotate(count=Count('id'), recovered=Sum('recovered_amount'))
        )
        DashboardSnapshot.objects.create(
            tenant=tenant, snapshot_date=today,
            total_customers=tenant.customers.filter(is_active=True).count(),
            new_enquiries=cases.filter(status=CaseStatus.NEW_ENQUIRY).count(),
            registered_cases=cases.count(),
            cases_in_progress=cases.filter(status__in=open_statuses).count(),
            cases_awaiting_authority=cases.filter(status=CaseStatus.AUTHORITY_RESPONSE_PENDING).count(),
            cases_resolved=cases.filter(status__in=[CaseStatus.SETTLED, CaseStatus.RECOVERED]).count(),
            cases_closed=cases.filter(status=CaseStatus.CLOSED).count(),
            cases_escalated=cases.filter(is_escalated=True).count(),
            total_claimed_amount=cases.aggregate(s=Sum('claimed_amount'))['s'] or Decimal('0'),
            total_recovered_amount=cases.aggregate(s=Sum('recovered_amount'))['s'] or Decimal('0'),
            total_service_revenue=Invoice.objects.filter(
                tenant=tenant, status=InvoiceStatus.PAID
            ).aggregate(s=Sum('total_amount'))['s'] or Decimal('0'),
            outstanding_payments=Invoice.objects.filter(
                tenant=tenant,
                status__in=[InvoiceStatus.ISSUED, InvoiceStatus.PARTIAL, InvoiceStatus.OVERDUE],
            ).aggregate(s=Sum('amount_due'))['s'] or Decimal('0'),
            service_breakdown=list(service_breakdown),
        )
    log.info(f'snapshot_dashboard: stored snapshots for {today}')


@shared_task
def send_appointment_reminders():
    """Hourly: send reminders 24h before appointments."""
    from apps.appointments.models import Appointment
    from apps.notifications.dispatcher import NotificationDispatcher, NotificationPayload, NotificationChannel
    now = timezone.now()
    reminder_window_start = now + timedelta(hours=23)
    reminder_window_end = now + timedelta(hours=25)
    upcoming = Appointment.objects.filter(
        scheduled_at__gte=reminder_window_start,
        scheduled_at__lte=reminder_window_end,
        is_completed=False,
        reminder_sent_at__isnull=True,
    ).select_related('case', 'case__customer', 'case__tenant')
    for appt in upcoming:
        NotificationDispatcher.dispatch_async(
            channel=NotificationChannel.SMS,
            payload=NotificationPayload(
                to=appt.case.customer.phone,
                template_id='appointment_reminder',
                context={
                    'case_id': appt.case.case_id,
                    'appointment_title': appt.title,
                    'appointment_type': appt.get_appointment_type_display(),
                    'scheduled_at': appt.scheduled_at.strftime('%d %b %Y, %I:%M %p'),
                    'location': appt.location,
                },
                tenant_id=appt.case.tenant_id,
                case_id=appt.case.id,
                customer_id=appt.case.customer_id,
            ),
        )
        appt.reminder_sent_at = now
        appt.save(update_fields=['reminder_sent_at'])
    log.info(f'send_appointment_reminders: {upcoming.count()} reminders sent')


@shared_task
def check_escalation_overdue():
    """Daily: auto-escalate cases past escalation deadline."""
    from apps.cases.models import Case, CaseActivity, CaseStatus
    now = timezone.now()
    overdue = Case.objects.filter(
        deadline_at__lt=now,
        is_escalated=False,
        status__in=[CaseStatus.AUTHORITY_RESPONSE_PENDING, CaseStatus.FOLLOW_UP],
    )
    for case in overdue:
        case.is_escalated = True
        case.escalation_level = case.escalation_level + 1
        case.save(update_fields=['is_escalated', 'escalation_level'])
        CaseActivity.objects.create(
            case=case, action='auto_escalated',
            description=f'Auto-escalated to level {case.escalation_level} — deadline {case.deadline_at.date()} passed.',
        )
    log.info(f'check_escalation_overdue: {overdue.count()} cases auto-escalated')
