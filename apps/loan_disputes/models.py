"""Loan & Recovery Agent Harassment — Division 06 (Priority 3) scaffold."""
from decimal import Decimal
from django.db import models


class LoanDisputeDetail(models.Model):
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE,
                                 related_name='loan_dispute_detail')
    dispute_type = models.CharField(max_length=40, choices=[
        ('unfair_recovery', 'Unfair Recovery Practices'),
        ('agent_harassment', 'Harassment by Collection Agents'),
        ('threatening_calls', 'Repeated Threatening Calls'),
        ('family_contact', 'Unauthorised Contact with Family'),
        ('workplace_harassment', 'Workplace Harassment by Recovery Agents'),
        ('incorrect_outstanding', 'Incorrect Outstanding Amount'),
        ('repayment_reconciliation', 'Loan Repayment Reconciliation'),
        ('incorrect_penalty', 'Incorrect Penalty'),
        ('account_closure', 'Loan Account Closure Issue'),
        ('noc_delay', 'NOC Delay'),
        ('settlement_letter', 'Settlement Letter Dispute'),
        ('credit_reporting', 'Credit Reporting Dispute'),
    ])
    lender_name = models.CharField(max_length=200)
    lender_type = models.CharField(max_length=20, choices=[
        ('bank', 'Bank'), ('nbfc', 'NBFC'), ('app', 'Digital Loan App'),
        ('other', 'Other')
    ])
    loan_account_number = models.CharField(max_length=40, blank=True)
    loan_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    outstanding_claimed = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    outstanding_actual = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    harassment_evidence_count = models.PositiveSmallIntegerField(default=0)
    rbi_complaint_ref = models.CharField(max_length=80, blank=True)
    police_complaint_ref = models.CharField(max_length=80, blank=True)
    resolution_status = models.CharField(max_length=30, default='pending',
        choices=[('pending', 'Pending'), ('lender_contacted', 'Lender Contacted'),
                 ('rbi_filed', 'RBI Complaint Filed'),
                 ('police_filed', 'Police Complaint Filed'),
                 ('resolved', 'Resolved'), ('rejected', 'Rejected')])
    created_at = models.DateTimeField(auto_now_add=True)
