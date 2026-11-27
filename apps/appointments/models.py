"""Appointments app — Hearings, meetings, deadlines."""
from django.db import models
from django.utils import timezone


class AppointmentType(models.TextChoices):
    HEARING_COURT = 'hearing_court', 'Court Hearing'
    HEARING_LABOUR = 'hearing_labour', 'Labour Office Hearing'
    HEARING_CONSUMER = 'hearing_consumer', 'Consumer Commission Hearing'
    BANK_MEETING = 'bank_meeting', 'Bank Meeting'
    ADVOCATE_APPOINTMENT = 'advocate', 'Advocate Consultation'
    CUSTOMER_CALL = 'customer_call', 'Customer Call'
    DOCUMENT_SUBMISSION = 'doc_submission', 'Document Submission Deadline'
    RESPONSE_DEADLINE = 'response_deadline', 'Response Deadline'
    ESCALATION_DEADLINE = 'escalation_deadline', 'Escalation Deadline'
    OTHER = 'other', 'Other'


class Appointment(models.Model):
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.PROTECT, related_name='appointments')
    case = models.ForeignKey('cases.Case', on_delete=models.CASCADE, related_name='appointments')
    title = models.CharField(max_length=200)
    appointment_type = models.CharField(max_length=30, choices=AppointmentType.choices, db_index=True)
    scheduled_at = models.DateTimeField(db_index=True)
    duration_minutes = models.PositiveIntegerField(default=30)
    location = models.CharField(max_length=255, blank=True,
        help_text='Address / video link / court name')
    authority = models.CharField(max_length=120, blank=True,
        help_text='Officer / bench / authority handling the hearing')
    attendees = models.ManyToManyField('accounts.User', blank=True, related_name='appointments')
    notes = models.TextField(blank=True)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    outcome = models.TextField(blank=True)
    rescheduled_from = models.ForeignKey('self', on_delete=models.SET_NULL,
                                          null=True, blank=True, related_name='rescheduled_to')
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'appointments_appointment'
        ordering = ['scheduled_at']
        indexes = [
            models.Index(fields=['case', 'scheduled_at']),
            models.Index(fields=['tenant', 'scheduled_at', 'is_completed']),
        ]

    @property
    def is_upcoming(self) -> bool:
        return self.scheduled_at > timezone.now() and not self.is_completed

    @property
    def is_overdue(self) -> bool:
        return self.scheduled_at < timezone.now() and not self.is_completed
