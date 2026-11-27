"""
Labour Claims vertical — Division 01 (Priority 1, flagship).

Models:
- EmploymentDetails: employer + employment period + designation + salary
- LabourCase: extends Case with labour-specific fields
- SalaryArrearsCalc / OvertimeCalc / GratuityCalc / LeaveEncashmentCalc:
  Pre-litigation calculation records

Calculators (pure functions in calculators.py):
- compute_salary_arrears()
- compute_overtime_pay()
- compute_gratuity()  per Payment of Gratuity Act 1972
- compute_leave_encashment()
- compute_full_final_settlement()

Government integrations (via apps.integrations):
- SAMADHAN 2.0 (apps.labour.gov.in)
- EPFO grievance (epfigms.gov.in)
- ESIC (esic.in)
- State Labour Commissioner
"""
from decimal import Decimal
from django.db import models
from django.utils import timezone


class EmploymentDetails(models.Model):
    """Customer's employment record — used for labour cases."""
    customer = models.ForeignKey('customers.Customer', on_delete=models.CASCADE,
                                  related_name='employments')
    employer_name = models.CharField(max_length=200)
    employer_address = models.TextField(blank=True)
    employer_city = models.CharField(max_length=80, blank=True)
    employer_state = models.CharField(max_length=80, blank=True)
    employer_gstin = models.CharField(max_length=20, blank=True)
    employer_pan = models.CharField(max_length=12, blank=True)
    hr_contact_name = models.CharField(max_length=120, blank=True)
    hr_contact_phone = models.CharField(max_length=15, blank=True)
    hr_contact_email = models.EmailField(blank=True)

    designation = models.CharField(max_length=120, blank=True)
    department = models.CharField(max_length=120, blank=True)
    employee_id = models.CharField(max_length=60, blank=True,
        help_text='Employee ID as assigned by employer')
    employment_type = models.CharField(max_length=30,
        choices=[('permanent', 'Permanent'), ('probation', 'Probation'),
                 ('contract', 'Contract'), ('temporary', 'Temporary'),
                 ('piece_rate', 'Piece-Rate Worker'), ('daily_wage', 'Daily Wage'),
                 ('consultant', 'Consultant')],
        default='permanent')

    date_of_joining = models.DateField(null=True, blank=True)
    date_of_leaving = models.DateField(null=True, blank=True)
    last_working_day = models.DateField(null=True, blank=True)
    is_currently_employed = models.BooleanField(default=True)

    # Salary
    monthly_gross_salary = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    monthly_basic = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    monthly_hra = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    monthly_special_allowance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    monthly_take_home = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    daily_wage = models.DecimalField(max_digits=10, decimal_places=2, default=0,
        help_text='For daily-wage workers')
    piece_rate = models.DecimalField(max_digits=10, decimal_places=2, default=0,
        help_text='Per-unit rate for piece-rate workers')
    overtime_rate_per_hour = models.DecimalField(max_digits=10, decimal_places=2, default=0,
        help_text='If different from statutory rate (2x normal wage per Factories Act)')

    # Statutory benefits
    is_pf_applicable = models.BooleanField(default=False)
    pf_account_number = models.CharField(max_length=30, blank=True)
    pf_uan = models.CharField(max_length=12, blank=True)
    is_esi_applicable = models.BooleanField(default=False)
    esi_number = models.CharField(max_length=20, blank=True)
    is_gratuity_applicable = models.BooleanField(default=False)

    # Termination reason
    termination_reason = models.CharField(max_length=200, blank=True)
    termination_type = models.CharField(max_length=40, blank=True,
        choices=[('resignation', 'Resignation'), ('forced_resignation', 'Forced Resignation'),
                 ('wrongful_termination', 'Wrongful Termination'),
                 ('retrenchment', 'Retrenchment'), ('layoff', 'Layoff'),
                 ('contract_end', 'Contract End'), ('dismissal', 'Dismissal'),
                 ('retirement', 'Retirement')])
    notice_period_served = models.BooleanField(default=False)
    notice_period_days_served = models.PositiveSmallIntegerField(default=0)
    notice_period_days_required = models.PositiveSmallIntegerField(default=30)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'labour_employment'
        ordering = ['-date_of_leaving']


class LabourCaseDetail(models.Model):
    """Labour-specific extension of Case. One-to-one with Case."""
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE,
                                 related_name='labour_detail')
    employment = models.ForeignKey(EmploymentDetails, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='labour_cases')

    labour_case_type = models.CharField(max_length=40,
        choices=[
            ('unpaid_salary', 'Unpaid Salary Recovery'),
            ('delayed_salary', 'Delayed Salary Complaint'),
            ('minimum_wage', 'Minimum Wage Claim'),
            ('overtime', 'Overtime Payment Recovery'),
            ('full_final', 'Full & Final Settlement'),
            ('notice_period', 'Notice Period Salary Dispute'),
            ('illegal_deduction', 'Illegal Salary Deduction'),
            ('gratuity', 'Gratuity Claim'),
            ('bonus', 'Bonus Payment Recovery'),
            ('leave_encashment', 'Leave Encashment Claim'),
            ('wrongful_termination', 'Wrongful Termination'),
            ('forced_resignation', 'Forced Resignation'),
            ('contract_violation', 'Employment Contract Violation'),
            ('contractor_wage', 'Contractor Wage Dispute'),
            ('pf_non_deposit', 'PF Non-Deposit Complaint'),
            ('esi_grievance', 'ESI Grievance'),
            ('maternity_benefit', 'Maternity Benefit Claim'),
            ('workplace_harassment', 'Workplace Harassment'),
            ('workplace_safety', 'Workplace Safety Grievance'),
            ('employee_compensation', 'Employee Compensation Claim'),
            ('retrenchment_benefit', 'Retrenchment & Layoff Benefit'),
            ('other', 'Other Labour Claim'),
        ])
    unpaid_period_start = models.DateField(null=True, blank=True)
    unpaid_period_end = models.DateField(null=True, blank=True)
    unpaid_months = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    claimed_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    computed_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0,
        help_text='Auto-computed from salary × months + overtime + gratuity etc.')
    employer_response_received = models.BooleanField(default=False)
    employer_response_summary = models.TextField(blank=True)
    filed_with_labour_dept = models.BooleanField(default=False)
    samadhan_reference = models.CharField(max_length=60, blank=True,
        help_text='SAMADHAN portal acknowledgement number')
    epfo_grievance_reference = models.CharField(max_length=60, blank=True)
    esi_grievance_reference = models.CharField(max_length=60, blank=True)
    advocate_engaged = models.BooleanField(default=False)
    court_case_filed = models.BooleanField(default=False)
    court_case_number = models.CharField(max_length=80, blank=True)
    conciliation_held = models.BooleanField(default=False)
    conciliation_outcome = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)


# ---------------------------------------------------------------------------
# Calculation records (immutable snapshots of computed amounts)
# ---------------------------------------------------------------------------
class CalculationRecord(models.Model):
    """Immutable record of an amount computed for a labour case."""
    case = models.ForeignKey('cases.Case', on_delete=models.CASCADE, related_name='labour_calculations')
    employment = models.ForeignKey(EmploymentDetails, on_delete=models.SET_NULL,
                                    null=True, blank=True)
    calc_type = models.CharField(max_length=30,
        choices=[('salary_arrears', 'Salary Arrears'),
                 ('overtime', 'Overtime Pay'),
                 ('gratuity', 'Gratuity'),
                 ('leave_encashment', 'Leave Encashment'),
                 ('full_final', 'Full & Final Settlement'),
                 ('notice_period', 'Notice Period Salary')])
    inputs = models.JSONField(default=dict)
    computed_amount = models.DecimalField(max_digits=12, decimal_places=2)
    formula_used = models.TextField(blank=True)
    legal_basis = models.TextField(blank=True,
        help_text='Statute + section reference, e.g. "Payment of Wages Act 1936, Sec 4"')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                                    null=True, blank=True,
                                    related_name='labour_calculations')

    class Meta:
        db_table = 'labour_calculation'
        ordering = ['-created_at']
