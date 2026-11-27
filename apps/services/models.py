"""
Services app — Service catalog of the 10 ClaimBridge divisions.

This is the canonical list of service categories and their sub-categories.
Each tenant can offer a subset of categories. Each Case links to a
ServiceCategory + ServiceSubcategory, which determines which workflow
and which Django app handles it.

The 10 divisions correspond to these apps:
  labour_claims, bank_lien, banking_disputes, consumer_claims,
  insurance_claims, loan_disputes, pension_claims, property_claims,
  cybercrime, other_claims
"""
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class ServiceCategory(models.Model):
    """Top-level service division (one of the 10)."""

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=80, unique=True, db_index=True)
    division_number = models.PositiveSmallIntegerField(unique=True)
    description = models.TextField(blank=True)
    app_name = models.CharField(max_length=60,
        help_text='Django app that handles this category, e.g. "labour_claims"')
    icon = models.CharField(max_length=60, blank=True,
        help_text='Bootstrap icon class, e.g. "bi-person-badge"')
    color = models.CharField(max_length=9, default='#1F4E79')
    priority = models.PositiveSmallIntegerField(default=3,
        help_text='1 = Priority 1 (ship first), 3 = Priority 3')
    is_flagship = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    # Pricing default
    default_fixed_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    default_consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    default_milestone_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'services_category'
        ordering = ['division_number']

    def __str__(self):
        return f'{self.division_number:02d}. {self.name}'

    @classmethod
    def get_by_app(cls, app_name: str) -> 'ServiceCategory | None':
        return cls.objects.filter(app_name=app_name).first()


class ServiceSubcategory(models.Model):
    """Specific complaint type within a division, e.g. "Unpaid salary recovery"."""
    category = models.ForeignKey(ServiceCategory, on_delete=models.CASCADE,
                                  related_name='subcategories')
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=120, db_index=True)
    description = models.TextField(blank=True)
    code = models.CharField(max_length=20,
        help_text='Short internal code, e.g. "LAB-01" for Labour claim #1')

    # Legal/authority context
    relevant_authorities = models.JSONField(default=list, blank=True,
        help_text='List of relevant authority slugs: ["samadhan","labour_dept","epfo"]')
    estimated_days = models.PositiveSmallIntegerField(default=30,
        help_text='Typical resolution time in days')
    typical_claim_amount_range = models.CharField(max_length=60, blank=True,
        help_text='e.g. "₹5,000 – ₹2,00,000"')

    # Eligibility checklist (used by AI Eligibility Assistant)
    required_documents = models.JSONField(default=list, blank=True)
    required_information = models.JSONField(default=list, blank=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'services_subcategory'
        ordering = ['code']
        unique_together = [('category', 'slug')]

    def __str__(self):
        return f'{self.category.division_number:02d}-{self.code}: {self.name}'


class ServicePackage(models.Model):
    """Pre-defined service packages with fee structure (legally compliant)."""
    category = models.ForeignKey(ServiceCategory, on_delete=models.CASCADE,
                                  related_name='packages')
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=100, db_index=True)
    description = models.TextField(blank=True)

    FEE_MODEL_CHOICES = [
        ('fixed', 'Fixed fee'),
        ('milestone', 'Milestone-based fee'),
        ('consultation', 'Hourly consultation'),
        ('success', 'Success-linked fee (compliance-checked)'),
    ]
    fee_model = models.CharField(max_length=20, choices=FEE_MODEL_CHOICES, default='fixed')
    base_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    milestone_count = models.PositiveSmallIntegerField(default=0)
    milestone_amounts = models.JSONField(default=list, blank=True)
    gst_applicable = models.BooleanField(default=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'services_package'
        ordering = ['category', 'name']

    def __str__(self):
        return f'{self.category.name} – {self.name}'


# ---------------------------------------------------------------------------
# Canonical seed data (10 divisions)
# ---------------------------------------------------------------------------
DIVISIONS_SEED = [
    {'division_number': 1, 'name': 'Employment Claims & Labour Recovery',
     'slug': 'labour-recovery', 'app_name': 'labour_claims',
     'icon': 'bi-person-badge', 'color': '#1F4E79', 'priority': 1, 'is_flagship': True,
     'description': 'Salary recovery, wrongful termination, gratuity, PF/ESI disputes.',
     'default_fixed_fee': '1500.00', 'default_consultation_fee': '500.00'},
    {'division_number': 2, 'name': 'Bank Lien, Hold & Account Freeze Resolution',
     'slug': 'bank-lien-freeze', 'app_name': 'bank_lien',
     'icon': 'bi-bank2', 'color': '#0D6EFD', 'priority': 1, 'is_flagship': True,
     'description': 'Cybercrime-related lien, partial lien release, full debit freeze, MHA SOP grievance.',
     'default_fixed_fee': '3000.00', 'default_consultation_fee': '750.00'},
    {'division_number': 3, 'name': 'Banking & Financial Grievance Resolution',
     'slug': 'banking-disputes', 'app_name': 'banking_disputes',
     'icon': 'bi-credit-card-2-front', 'color': '#6610F2', 'priority': 2,
     'description': 'Failed UPI/NEFT/RTGS, unauthorised debits, banking Ombudsman escalation.',
     'default_fixed_fee': '1000.00', 'default_consultation_fee': '400.00'},
    {'division_number': 4, 'name': 'Consumer Complaint & Refund Recovery',
     'slug': 'consumer-claims', 'app_name': 'consumer_claims',
     'icon': 'bi-bag-check', 'color': '#E83E8C', 'priority': 2,
     'description': 'E-commerce refunds, defective products, service deficiency, Consumer Commission.',
     'default_fixed_fee': '1000.00', 'default_consultation_fee': '400.00'},
    {'division_number': 5, 'name': 'Insurance Claims & Recovery',
     'slug': 'insurance-claims', 'app_name': 'insurance_claims',
     'icon': 'bi-shield-check', 'color': '#198754', 'priority': 3,
     'description': 'Health/motor/life insurance disputes, IRDAI Bima Bharosa escalation.',
     'default_fixed_fee': '1500.00', 'default_consultation_fee': '500.00'},
    {'division_number': 6, 'name': 'Loan & Recovery Agent Harassment',
     'slug': 'loan-disputes', 'app_name': 'loan_disputes',
     'icon': 'bi-exclamation-triangle', 'color': '#DC3545', 'priority': 3,
     'description': 'Unfair recovery practices, RBI harassment complaints, NOC disputes.',
     'default_fixed_fee': '1500.00', 'default_consultation_fee': '500.00'},
    {'division_number': 7, 'name': 'Pension, Retirement & Employee Benefits',
     'slug': 'pension-benefits', 'app_name': 'pension_claims',
     'icon': 'bi-hourglass-split', 'color': '#FD7E14', 'priority': 3,
     'description': 'Pension delays, gratuity settlement, PF withdrawal/transfer.',
     'default_fixed_fee': '1200.00', 'default_consultation_fee': '400.00'},
    {'division_number': 8, 'name': 'Property & Real Estate Claims',
     'slug': 'property-claims', 'app_name': 'property_claims',
     'icon': 'bi-building', 'color': '#20C997', 'priority': 3,
     'description': 'Builder refunds, RERA, delayed possession, rental deposit recovery.',
     'default_fixed_fee': '2500.00', 'default_consultation_fee': '750.00'},
    {'division_number': 9, 'name': 'Digital Payment & Online Fraud Assistance',
     'slug': 'cybercrime-fraud', 'app_name': 'cybercrime',
     'icon': 'bi-shield-lock', 'color': '#0DCAF0', 'priority': 2,
     'description': 'UPI fraud, online banking fraud, NCRP complaint, victim recovery.',
     'default_fixed_fee': '2000.00', 'default_consultation_fee': '600.00'},
    {'division_number': 10, 'name': 'Other Claims & Grievance Assistance',
     'slug': 'other-claims', 'app_name': 'other_claims',
     'icon': 'bi-three-dots', 'color': '#6C757D', 'priority': 3,
     'description': 'Government benefits, electricity/water bills, hospital billing, etc.',
     'default_fixed_fee': '800.00', 'default_consultation_fee': '300.00'},
]
