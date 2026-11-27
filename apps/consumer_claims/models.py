"""Consumer Claims — Division 04 (Priority 2) scaffold."""
from decimal import Decimal
from django.db import models


class ConsumerClaimDetail(models.Model):
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE,
                                 related_name='consumer_detail')
    claim_type = models.CharField(max_length=40, choices=[
        ('ecommerce_refund', 'E-commerce Refund Dispute'),
        ('non_delivery', 'Non-Delivery Complaint'),
        ('defective_product', 'Defective Product Claim'),
        ('warranty', 'Warranty Claim Dispute'),
        ('replacement', 'Replacement Dispute'),
        ('service_provider', 'Service-Provider Dispute'),
        ('unfair_trade', 'Unfair Trade Practice'),
        ('misleading_ad', 'Misleading Advertisement'),
        ('subscription_cancel', 'Subscription Cancellation'),
        ('unauthorized_subscription', 'Unauthorised Subscription Deduction'),
        ('online_course_refund', 'Online Course Refund'),
        ('travel_refund', 'Travel Booking Refund'),
        ('hotel_booking', 'Hotel Booking Dispute'),
        ('airline_refund', 'Airline Refund Assistance'),
        ('telecom_billing', 'Telecom Billing Dispute'),
        ('isp_complaint', 'Internet Service Complaint'),
        ('repair_service', 'Repair Service Dispute'),
        ('builder_deficiency', 'Builder Service Deficiency'),
        ('consumer_contract', 'Consumer Contract Dispute'),
        ('commission', 'Consumer Commission Case'),
    ])
    disputed_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    purchase_date = models.DateField(null=True, blank=True)
    seller_name = models.CharField(max_length=200, blank=True)
    seller_gstin = models.CharField(max_length=20, blank=True)
    invoice_number = models.CharField(max_length=80, blank=True)
    product_or_service = models.CharField(max_length=200, blank=True)
    national_consumer_helpline_ref = models.CharField(max_length=80, blank=True)
    consumer_commission_ref = models.CharField(max_length=80, blank=True)
    resolution_status = models.CharField(max_length=30, default='pending',
        choices=[('pending', 'Pending'), ('seller_contacted', 'Seller Contacted'),
                 ('helpline_filed', 'National Consumer Helpline Filed'),
                 ('commission_filed', 'Consumer Commission Case Filed'),
                 ('resolved', 'Resolved'), ('rejected', 'Rejected')])
    created_at = models.DateTimeField(auto_now_add=True)
