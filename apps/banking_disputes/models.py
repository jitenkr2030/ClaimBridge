"""Banking Disputes — Division 03 (Priority 2) scaffold."""
from decimal import Decimal
from django.db import models


class BankingDisputeDetail(models.Model):
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE,
                                 related_name='banking_dispute_detail')
    dispute_type = models.CharField(max_length=40, choices=[
        ('unauthorized_debit', 'Unauthorised Debit'),
        ('failed_upi', 'Failed UPI Payment Refund'),
        ('failed_imps', 'Failed IMPS Transaction'),
        ('failed_neft', 'Failed NEFT/RTGS Transaction'),
        ('duplicate_txn', 'Duplicate Transaction'),
        ('incorrect_charge', 'Incorrect Bank Charge'),
        ('wrongful_penalty', 'Wrongful Penalty'),
        ('incorrect_emi', 'Incorrect Loan EMI Deduction'),
        ('credit_card_billing', 'Credit Card Billing Dispute'),
        ('credit_card_unauthorized', 'Credit Card Unauthorised Transaction'),
        ('debit_card_dispute', 'Debit Card Transaction Dispute'),
        ('account_restriction', 'Account Restriction Complaint'),
        ('account_closure', 'Account Closure Dispute'),
        ('incorrect_interest', 'Incorrect Interest Calculation'),
        ('loan_foreclosure', 'Loan Foreclosure Dispute'),
        ('recovery_agent', 'Wrongful Recovery Agent'),
        ('service_deficiency', 'Banking Service Deficiency'),
        ('credit_bureau', 'Incorrect Credit Bureau Reporting'),
        ('cibil_correction', 'CIBIL Report Correction'),
        ('ombudsman', 'Banking Ombudsman Complaint'),
    ])
    disputed_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    transaction_date = models.DateField(null=True, blank=True)
    utr_rrn = models.CharField(max_length=30, blank=True)
    bank_complaint_reference = models.CharField(max_length=80, blank=True)
    bank_complaint_filed_at = models.DateTimeField(null=True, blank=True)
    rbi_cms_reference = models.CharField(max_length=80, blank=True,
        help_text='RBI CMS complaint reference after escalation')
    rbi_cms_filed_at = models.DateTimeField(null=True, blank=True)
    ombudsman_reference = models.CharField(max_length=80, blank=True)
    resolution_status = models.CharField(max_length=30, default='pending',
        choices=[('pending', 'Pending'), ('bank_filed', 'Filed with Bank'),
                 ('bank_responded', 'Bank Responded'),
                 ('rbi_escalated', 'Escalated to RBI CMS'),
                 ('ombudsman', 'Banking Ombudsman Engaged'),
                 ('resolved', 'Resolved'), ('rejected', 'Rejected')])
    created_at = models.DateTimeField(auto_now_add=True)
