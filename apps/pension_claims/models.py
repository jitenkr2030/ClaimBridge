"""Pension, Retirement & Employee Benefits — Division 07 (Priority 3) scaffold."""
from decimal import Decimal
from django.db import models


class PensionClaimDetail(models.Model):
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE,
                                 related_name='pension_detail')
    claim_type = models.CharField(max_length=40, choices=[
        ('delayed_pension', 'Delayed Pension'),
        ('pension_calculation', 'Pension Calculation Dispute'),
        ('retirement_benefits', 'Pending Retirement Benefits'),
        ('gratuity_settlement', 'Gratuity Settlement'),
        ('pf_withdrawal', 'PF Withdrawal Assistance'),
        ('pf_transfer', 'PF Transfer Issue'),
        ('pf_account_correction', 'PF Account Correction'),
        ('esi_benefit', 'ESI Benefit Assistance'),
        ('employee_insurance', 'Employee Insurance Benefits'),
        ('family_pension', 'Family Pension Documentation'),
        ('retirement_settlement', 'Retirement Settlement Dispute'),
        ('employer_benefit', 'Employer Benefit Non-Payment'),
    ])
    employer_name = models.CharField(max_length=200, blank=True)
    epfo_office = models.CharField(max_length=120, blank=True)
    uan = models.CharField(max_length=12, blank=True)
    pf_account_number = models.CharField(max_length=30, blank=True)
    esi_number = models.CharField(max_length=20, blank=True)
    ppo_number = models.CharField(max_length=30, blank=True,
        help_text='Pension Payment Order number')
    claimed_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    epfo_grievance_ref = models.CharField(max_length=80, blank=True)
    resolution_status = models.CharField(max_length=30, default='pending',
        choices=[('pending', 'Pending'), ('epfo_filed', 'EPFO Grievance Filed'),
                 ('resolved', 'Resolved'), ('rejected', 'Rejected')])
    created_at = models.DateTimeField(auto_now_add=True)
