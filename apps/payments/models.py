"""
Payments app — Cashfree payment gateway integration.

Flow:
1. POST /api/payments/initiate {invoice_id} -> creates Payment record, returns Cashfree payment_session_id
2. Customer completes payment on Cashfree-hosted page (or SDK in mobile app)
3. Cashfree sends webhook to /api/payments/webhook (signed)
4. Webhook verifies signature, marks Payment PAID, marks Invoice PAID, triggers notifications
"""
import hashlib
import hmac
import json
import uuid
from decimal import Decimal
import logging
from django.db import models
from django.conf import settings
from django.utils import timezone

log = logging.getLogger(__name__)


class PaymentStatus(models.TextChoices):
    INITIATED = 'initiated', 'Initiated'
    PENDING = 'pending', 'Pending'
    SUCCESS = 'success', 'Success'
    FAILED = 'failed', 'Failed'
    REFUNDED = 'refunded', 'Refunded'
    CANCELLED = 'cancelled', 'Cancelled'


class Payment(models.Model):
    payment_id = models.CharField(max_length=40, unique=True, db_index=True,
        help_text='Internal: PAY-YYYY-NNNNN')
    cashfree_order_id = models.CharField(max_length=64, blank=True, db_index=True,
        help_text='Cashfree order_id returned by /orders endpoint')
    cashfree_payment_id = models.CharField(max_length=80, blank=True,
        help_text='Cashfree cf_payment_id returned after success')

    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.PROTECT, related_name='payments')
    invoice = models.ForeignKey('billing.Invoice', on_delete=models.PROTECT,
                                 related_name='payments', null=True, blank=True)
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT,
                                 related_name='payments')
    case = models.ForeignKey('cases.Case', on_delete=models.SET_NULL,
                              null=True, blank=True, related_name='payments')

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=4, default='INR')
    status = models.CharField(max_length=20, choices=PaymentStatus.choices,
                              default=PaymentStatus.INITIATED, db_index=True)

    payment_method = models.CharField(max_length=40, blank=True,
        help_text='upi / cc / dc / nb / wallet')
    payment_details = models.JSONField(default=dict, blank=True)

    error_code = models.CharField(max_length=40, blank=True)
    error_message = models.CharField(max_length=200, blank=True)

    initiated_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)
    refunded_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'payments_payment'
        ordering = ['-initiated_at']
        indexes = [
            models.Index(fields=['tenant', 'status']),
            models.Index(fields=['customer', 'status']),
        ]

    def __str__(self):
        return f'{self.payment_id} {self.amount} {self.currency} [{self.status}]'

    @classmethod
    def generate_payment_id(cls) -> str:
        year = timezone.now().year
        prefix = f'PAY-{year}-'
        last = cls.objects.filter(payment_id__startswith=prefix).order_by('-payment_id').first()
        seq = (int(last.payment_id[-6:]) + 1) if last else 1
        return f'{prefix}{seq:06d}'

    def mark_success(self, cashfree_payment_id: str, payment_method: str = '', details: dict = None):
        self.status = PaymentStatus.SUCCESS
        self.cashfree_payment_id = cashfree_payment_id
        self.payment_method = payment_method
        self.payment_details = details or {}
        self.completed_at = timezone.now()
        self.save()
        # Mark invoice paid
        if self.invoice:
            self.invoice.amount_paid += self.amount
            self.invoice.compute_totals()
            if self.invoice.amount_due <= 0:
                self.invoice.mark_paid()
            else:
                self.invoice.status = 'partial'
                self.invoice.save()
        # Trigger notifications
        from apps.notifications.dispatcher import NotificationDispatcher, NotificationPayload, NotificationChannel
        NotificationDispatcher.dispatch_async(
            channel=NotificationChannel.SMS,
            payload=NotificationPayload(
                to=self.customer.phone,
                template_id='payment_success',
                context={
                    'amount': str(self.amount),
                    'invoice': self.invoice.invoice_number if self.invoice else '',
                    'payment_id': self.payment_id,
                },
                tenant_id=self.tenant_id,
                customer_id=self.customer_id,
            ),
        )

    def mark_failed(self, error_code: str = '', error_message: str = ''):
        self.status = PaymentStatus.FAILED
        self.error_code = error_code
        self.error_message = error_message
        self.save()
