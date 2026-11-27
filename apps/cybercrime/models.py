"""Digital Payment & Online Fraud Assistance — Division 09 (Priority 2) scaffold.

CRITICAL: Two distinct case types in this division:
1. FRAUD VICTIM — customer lost money to fraud; needs NCRP filing + bank coordination
2. RESTRICTED ACCOUNT HOLDER — customer's account frozen during someone else's
   fraud investigation (handled via bank_lien app, not here)
"""
from decimal import Decimal
from django.db import models


class CybercrimeCaseDetail(models.Model):
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE,
                                 related_name='cybercrime_detail')
    case_subtype = models.CharField(max_length=40, choices=[
        ('upi_fraud', 'UPI Fraud'),
        ('online_banking_fraud', 'Online Banking Fraud'),
        ('card_fraud', 'Card Fraud'),
        ('wallet_fraud', 'Wallet Fraud'),
        ('fake_investment', 'Fake Investment Scheme'),
        ('online_marketplace_fraud', 'Online Marketplace Fraud'),
        ('digital_loan_app_harassment', 'Digital Loan App Harassment'),
        ('identity_misuse', 'Identity Misuse'),
        ('unauthorized_payment', 'Unauthorised Payment Dispute'),
        ('phishing', 'Phishing Attack'),
        ('other', 'Other Cyber Fraud'),
    ], help_text='Victim-only cases — restricted account holders use bank_lien app')
    fraud_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    fraud_date = models.DateField(null=True, blank=True)
    fraudster_details = models.JSONField(default=list, blank=True,
        help_text='List of fraudster accounts: UPI IDs, phone numbers, account numbers')
    ncrp_complaint_filed = models.BooleanField(default=False)
    ncrp_reference = models.CharField(max_length=80, blank=True)
    state_cyber_cell_complaint = models.BooleanField(default=False)
    state_cyber_cell_fir = models.CharField(max_length=80, blank=True)
    bank_grievance_filed = models.BooleanField(default=False)
    bank_grievance_reference = models.CharField(max_length=80, blank=True)
    payment_intermediary_engaged = models.BooleanField(default=False,
        help_text='Engaged UPI app / wallet provider for chargeback')
    evidence_preserved = models.BooleanField(default=False)
    timeline_prepared = models.BooleanField(default=False)
    amount_recovered = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    resolution_status = models.CharField(max_length=30, default='pending',
        choices=[('pending', 'Pending'), ('ncrp_filed', 'NCRP Filed'),
                 ('bank_grievance_filed', 'Bank Grievance Filed'),
                 ('investigation', 'Under Investigation'),
                 ('partial_recovery', 'Partial Recovery'),
                 ('recovered', 'Recovered'),
                 ('closed_unrecovered', 'Closed — Unrecoverable')])
    created_at = models.DateTimeField(auto_now_add=True)
