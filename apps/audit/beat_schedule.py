"""Celery beat schedule — registered via django_celery_beat DatabaseScheduler.

This module provides the canonical schedule as Python constants. On first
deployment, run:

    python manage.py sync_celery_schedule

to populate the PeriodicTask table. After that, schedule changes can be
made via Django admin (CELERY_TASK >> Periodic tasks).
"""
from celery.schedules import crontab

BEAT_SCHEDULE = {
    'check-missed-deadlines': {
        'task': 'apps.audit.tasks.check_missed_deadlines',
        'schedule': crontab(minute='*/30'),  # every 30 minutes
    },
    'check-document-expiry': {
        'task': 'apps.audit.tasks.check_document_expiry',
        'schedule': crontab(hour='8', minute='0'),  # daily 8 AM
    },
    'check-case-health': {
        'task': 'apps.audit.tasks.check_case_health',
        'schedule': crontab(hour='9', minute='0'),  # daily 9 AM
    },
    'enforce-data-retention': {
        'task': 'apps.audit.tasks.enforce_data_retention',
        'schedule': crontab(hour='2', minute='0', day_of_week='0'),  # weekly Sunday 2 AM
    },
    'detect-access-anomalies': {
        'task': 'apps.audit.tasks.detect_access_anomalies',
        'schedule': crontab(minute='0'),  # hourly
    },
    'snapshot-dashboard': {
        'task': 'apps.audit.tasks.snapshot_dashboard',
        'schedule': crontab(hour='23', minute='0'),  # daily 11 PM
    },
    'send-appointment-reminders': {
        'task': 'apps.audit.tasks.send_appointment_reminders',
        'schedule': crontab(minute='0'),  # hourly
    },
    'check-escalation-overdue': {
        'task': 'apps.audit.tasks.check_escalation_overdue',
        'schedule': crontab(hour='6', minute='0'),  # daily 6 AM
    },
}
