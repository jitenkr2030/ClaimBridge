"""
Recovery app — Recovery transactions + settlements.

CRITICAL: ClaimBridge does NOT receive disputed recovery money in its own
account without a properly authorised and legally compliant arrangement.
RecoveryTransaction records EVIDENCE of recovery (amount, date, source, proof)
— it does NOT move money through ClaimBridge accounts.

Use Settlement model when recovery money flows via an escrow/trust arrangement.
"""
from decimal import Decimal
from django.db import models
from django.utils import timezone


class RecoveryTransaction(models.Model):
    """Evidence of a recovery — money returned to customer by the counter-party."""
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.PROTECT, related_name='recoveries')
    case = models.ForeignKey('cases.Case', on_delete=models.CASCADE, related_name='recoveries')
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT,
                                  related_name='recoveries')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    recovery_date = models.DateField()
    recovered_from = models.CharField(max_length=200,
        help_text='Bank / employer / company / authority that returned the money')
    method = models.CharField(max_length=40, choices=[
        ('bank_transfer', 'Bank Transfer to Customer'),
        ('cheque', 'Cheque to Customer'),
        ('cash', 'Cash to Customer'),
        ('account_credit', 'Credited Back to Affected Account'),
        ('upi_refund', 'UPI Refund'),
        ('other', 'Other'),
    ])
    reference_number = models.CharField(max_length=80, blank=True,
        help_text='UTR / RRN / cheque number')
    evidence_document = models.ForeignKey('documents.Document', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='recovery_evidences')
    notes = models.TextField(blank=True)

    verified_by = models.ForeignKey('staff.Employee', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='verified_recoveries')
    verified_at = models.DateTimeField(null=True, blank=True)
    is_partial = models.BooleanField(default=False)
    instalment_number = models.PositiveSmallIntegerField(default=1)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'recovery_transaction'
        ordering = ['-recovery_date']
        indexes = [models.Index(fields=['case', 'recovery_date'])]

    def __str__(self):
        return f'₹{self.amount} from {self.recovered_from} on {self.recovery_date}'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update case financials
        case = self.case
        case.recovered_amount = sum(r.amount for r in case.recoveries.all()) or Decimal('0')
        case.outstanding_amount = max(case.claimed_amount - case.recovered_amount, Decimal('0'))
        case.save(update_fields=['recovered_amount', 'outstanding_amount', 'updated_at'])
        # Update customer aggregates
        self.customer.update_aggregates()


class Settlement(models.Model):
    """Settlement agreement — record terms + escrow details when applicable."""
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE, related_name='settlement')
    settlement_amount = models.DecimalField(max_digits=14, decimal_places=2)
    settlement_date = models.DateField()
    terms = models.TextField()
    is_via_escrow = models.BooleanField(default=False,
        help_text='True if recovery money routed via regulated escrow, not directly to ClaimBridge')
    escrow_provider = models.CharField(max_length=120, blank=True)
    customer_signed_at = models.DateTimeField(null=True, blank=True)
    counterparty_signed_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'recovery_settlement'
