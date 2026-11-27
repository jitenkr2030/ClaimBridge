"""
Advocates app — Advocate portal foundation.

Critical compliance (Bar Council of India Rule 20):
- Advocates cannot charge contingency fees tied to litigation outcomes.
- Advocate professional fees are SEPARATE from ClaimBridge service fees.
- Advocate maintains an independent professional relationship with their client.
- ClaimBridge coordinates — it does not direct the advocate's legal work.
"""
from django.db import models
from django.utils import timezone


class Advocate(models.Model):
    """Advocate profile (linked to a User with role=advocate)."""
    user = models.OneToOneField('accounts.User', on_delete=models.CASCADE, related_name='advocate_profile')
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.PROTECT, related_name='advocates')

    # Bar Council enrolment
    bar_enrolment_number = models.CharField(max_length=40, unique=True)
    bar_council_state = models.CharField(max_length=80)
    enrolment_date = models.DateField()
    bar_verification_status = models.CharField(max_length=20,
        choices=[('pending', 'Pending'), ('verified', 'Verified'), ('rejected', 'Rejected')],
        default='pending')
    bar_verified_at = models.DateTimeField(null=True, blank=True)
    bar_verified_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='verified_advocates')

    # Practice
    practice_location = models.CharField(max_length=120)
    primary_specialisation = models.CharField(max_length=80,
        choices=[('civil', 'Civil'), ('criminal', 'Criminal'), ('consumer', 'Consumer'),
                 ('banking', 'Banking'), ('labour', 'Labour'), ('cybercrime', 'Cybercrime'),
                 ('property', 'Property'), ('constitutional', 'Constitutional'),
                 ('corporate', 'Corporate')])
    secondary_specialisations = models.JSONField(default=list, blank=True)
    courts_of_appearance = models.JSONField(default=list, blank=True)
    languages = models.JSONField(default=list, blank=True)

    # Availability
    is_accepting_cases = models.BooleanField(default=True)
    typical_response_hours = models.PositiveSmallIntegerField(default=24)
    is_active = models.BooleanField(default=True)

    # Fee structure (PROFESSIONAL fees only — separate from ClaimBridge service fees)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    drafting_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    appearance_fee_per_hearing = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Stats
    assigned_cases_count = models.PositiveIntegerField(default=0)
    completed_cases_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'advocates_advocate'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', 'is_active', 'is_accepting_cases']),
            models.Index(fields=['bar_verification_status']),
        ]

    def __str__(self):
        return f'Adv. {self.user.full_name} ({self.bar_enrolment_number})'


class AdvocateClientAuthorisation(models.Model):
    """
    Written authorisation from customer to advocate, captured in the system.
    Required BEFORE any document sharing or hearing representation.
    """
    advocate = models.ForeignKey(Advocate, on_delete=models.CASCADE, related_name='client_authorisations')
    customer = models.ForeignKey('customers.Customer', on_delete=models.CASCADE,
                                  related_name='advocate_authorisations')
    case = models.ForeignKey('cases.Case', on_delete=models.CASCADE,
                              related_name='advocate_authorisations', null=True, blank=True)
    authorisation_type = models.CharField(max_length=40,
        choices=[('vakalatnama', 'Vakalatnama'), ('limited', 'Limited Representation'),
                 ('consultation_only', 'Consultation Only')])
    scope = models.TextField(help_text='Scope of authorisation — what the advocate may and may not do.')
    signed_at = models.DateTimeField()
    expires_at = models.DateTimeField(null=True, blank=True)
    document = models.ForeignKey('documents.Document', on_delete=models.SET_NULL,
                                  null=True, blank=True, related_name='authorisations')
    is_active = models.BooleanField(default=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'advocates_client_authorisation'
        ordering = ['-signed_at']
