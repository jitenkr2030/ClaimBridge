"""Property & Real Estate Claims — Division 08 (Priority 3) scaffold."""
from decimal import Decimal
from django.db import models


class PropertyClaimDetail(models.Model):
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE,
                                 related_name='property_detail')
    claim_type = models.CharField(max_length=40, choices=[
        ('builder_refund', 'Builder Refund Dispute'),
        ('delayed_possession', 'Delayed Possession Claim'),
        ('rera_complaint', 'RERA Complaint'),
        ('booking_refund', 'Booking Amount Refund Dispute'),
        ('builder_agreement', 'Builder Agreement Dispute'),
        ('maintenance_charge', 'Maintenance Charge Dispute'),
        ('security_deposit', 'Security Deposit Recovery'),
        ('rental_deposit', 'Rental Deposit Dispute'),
        ('property_service', 'Property Service Deficiency'),
        ('real_estate_documentation', 'Real Estate Documentation'),
    ])
    builder_name = models.CharField(max_length=200, blank=True)
    project_name = models.CharField(max_length=200, blank=True)
    rera_registration = models.CharField(max_length=40, blank=True)
    property_value = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    booking_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    promised_handover_date = models.DateField(null=True, blank=True)
    actual_handover_date = models.DateField(null=True, blank=True)
    rera_complaint_ref = models.CharField(max_length=80, blank=True)
    resolution_status = models.CharField(max_length=30, default='pending',
        choices=[('pending', 'Pending'), ('builder_contacted', 'Builder Contacted'),
                 ('rera_filed', 'RERA Complaint Filed'),
                 ('resolved', 'Resolved'), ('rejected', 'Rejected')])
    created_at = models.DateTimeField(auto_now_add=True)
