"""Insurance Claims — Division 05 (Priority 3) scaffold."""
from decimal import Decimal
from django.db import models


class InsuranceClaimDetail(models.Model):
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE,
                                 related_name='insurance_detail')
    insurance_type = models.CharField(max_length=40, choices=[
        ('health', 'Health Insurance'), ('motor', 'Motor Insurance'),
        ('life', 'Life Insurance'), ('accidental', 'Accidental Insurance'),
        ('home', 'Home Insurance'), ('travel', 'Travel Insurance'),
    ])
    insurer_name = models.CharField(max_length=200)
    policy_number = models.CharField(max_length=80)
    claim_number = models.CharField(max_length=80, blank=True)
    claim_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    claim_filing_date = models.DateField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    irdai_bima_bharosa_ref = models.CharField(max_length=80, blank=True)
    ombudsman_ref = models.CharField(max_length=80, blank=True)
    resolution_status = models.CharField(max_length=30, default='pending',
        choices=[('pending', 'Pending'), ('insurer_contacted', 'Insurer Contacted'),
                 ('claim_filed', 'Claim Filed'), ('claim_rejected', 'Claim Rejected'),
                 ('bima_bharosa', 'Bima Bharosa Filed'),
                 ('ombudsman', 'Ombudsman Engaged'),
                 ('resolved', 'Resolved')])
    created_at = models.DateTimeField(auto_now_add=True)
