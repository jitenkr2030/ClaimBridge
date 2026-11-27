"""
Billing app — Invoices + GST.

Critical: ClaimBridge service fees and Advocate professional fees are
SEPARATE invoice streams (Bar Council Rule 20 compliance).
"""
from decimal import Decimal
from django.db import models
from django.utils import timezone


class InvoiceType(models.TextChoices):
    SERVICE_FEE = 'service_fee', 'Service Fee (ClaimBridge)'
    ADVOCATE_FEE = 'advocate_fee', 'Advocate Professional Fee'
    CONSULTATION = 'consultation', 'Consultation Charge'
    DOCUMENTATION = 'documentation', 'Documentation Fee'
    MILESTONE = 'milestone', 'Milestone Fee'
    REFUND = 'refund', 'Refund / Credit Note'


class InvoiceStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    ISSUED = 'issued', 'Issued'
    PARTIAL = 'partial', 'Partially Paid'
    PAID = 'paid', 'Paid'
    OVERDUE = 'overdue', 'Overdue'
    CANCELLED = 'cancelled', 'Cancelled'
    REFUNDED = 'refunded', 'Refunded'


class Invoice(models.Model):
    invoice_number = models.CharField(max_length=30, unique=True, db_index=True,
        help_text='CB-INV-YYYY-NNNNN')
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.PROTECT, related_name='invoices')
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT, related_name='invoices')
    case = models.ForeignKey('cases.Case', on_delete=models.SET_NULL,
                              null=True, blank=True, related_name='invoices')
    advocate = models.ForeignKey('advocates.Advocate', on_delete=models.SET_NULL,
                                  null=True, blank=True, related_name='invoices',
                                  help_text='Set only for advocate_fee invoices')

    invoice_type = models.CharField(max_length=20, choices=InvoiceType.choices, default=InvoiceType.SERVICE_FEE)
    status = models.CharField(max_length=20, choices=InvoiceStatus.choices,
                              default=InvoiceStatus.DRAFT, db_index=True)

    # Money
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('18.00'))
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cess_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    amount_due = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Line items
    line_items = models.JSONField(default=list,
        help_text='[{"description":"Case intake fee","qty":1,"rate":1500,"amount":1500}, ...]')

    issued_at = models.DateTimeField(default=timezone.now)
    due_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'billing_invoice'
        ordering = ['-issued_at']
        indexes = [
            models.Index(fields=['tenant', 'status']),
            models.Index(fields=['customer', 'status']),
            models.Index(fields=['case', 'invoice_type']),
        ]

    def __str__(self):
        return f'{self.invoice_number} ({self.invoice_type})'

    @classmethod
    def generate_invoice_number(cls, tenant) -> str:
        year = timezone.now().year
        prefix = f'CB-INV-{year}-'
        last = cls.objects.filter(invoice_number__startswith=prefix).order_by('-invoice_number').first()
        seq = (int(last.invoice_number[-5:]) + 1) if last else 1
        return f'{prefix}{seq:05d}'

    def compute_totals(self):
        """Recompute subtotal, GST, total from line_items."""
        subtotal = sum(Decimal(str(li.get('amount', 0))) for li in self.line_items)
        self.subtotal = subtotal
        self.gst_amount = (subtotal * self.gst_rate / Decimal('100')).quantize(Decimal('0.01'))
        self.total_amount = subtotal + self.gst_amount + self.cess_amount
        self.amount_due = self.total_amount - self.amount_paid
        return self

    def mark_paid(self):
        self.amount_paid = self.total_amount
        self.amount_due = 0
        self.status = InvoiceStatus.PAID
        self.paid_at = timezone.now()
        self.save()
