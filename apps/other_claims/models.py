"""Other Claims & Grievance Assistance — Division 10 (Priority 3) scaffold."""
from decimal import Decimal
from django.db import models


class OtherClaimDetail(models.Model):
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE,
                                 related_name='other_detail')
    claim_type = models.CharField(max_length=40, choices=[
        ('govt_benefit', 'Government Benefit Payment Dispute'),
        ('scholarship', 'Scholarship Payment Delay'),
        ('pension_scheme', 'Pension Scheme Grievance'),
        ('electricity_bill', 'Electricity Billing Dispute'),
        ('water_bill', 'Water Billing Dispute'),
        ('telecom_service', 'Telecom Service Dispute'),
        ('public_service', 'Public Service Deficiency'),
        ('education_fee', 'Education Fee Refund'),
        ('hospital_billing', 'Hospital Billing Dispute'),
        ('diagnostic_billing', 'Diagnostic / Service Billing'),
        ('transport_service', 'Transport Service Dispute'),
        ('other_documented', 'Other Documented Monetary Claim'),
    ])
    authority_name = models.CharField(max_length=200, blank=True)
    consumer_number = models.CharField(max_length=80, blank=True,
        help_text='Consumer/Connection/Customer number for utility bills')
    claimed_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cpgrams_reference = models.CharField(max_length=80, blank=True,
        help_text='CPGRAMS reference for public authority grievances')
    resolution_status = models.CharField(max_length=30, default='pending',
        choices=[('pending', 'Pending'), ('authority_contacted', 'Authority Contacted'),
                 ('cpgrams_filed', 'CPGRAMS Filed'),
                 ('resolved', 'Resolved'), ('rejected', 'Rejected')])
    created_at = models.DateTimeField(auto_now_add=True)
