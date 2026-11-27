"""
Labour claims calculators — pure functions implementing Indian statutory formulas.

References:
- Minimum Wages Act 1948
- Payment of Wages Act 1936
- Factories Act 1948 (Sec 59: Overtime)
- Payment of Gratuity Act 1972 (Sec 4)
- Industrial Disputes Act 1947 (Sec 19: Notice period; Sec 25F: Retrenchment)
- Payment of Bonus Act 1965
- Maternity Benefit Act 2017
"""
from decimal import Decimal
from datetime import date, timedelta
from dataclasses import dataclass
from typing import Optional


# ---------------------------------------------------------------------------
# Salary arrears
# ---------------------------------------------------------------------------
@dataclass
class SalaryArrearsInput:
    monthly_salary: Decimal
    unpaid_period_start: date
    unpaid_period_end: date
    daily_wage: Optional[Decimal] = None  # If worker is daily-wage


@dataclass
class SalaryArrearsResult:
    computed_amount: Decimal
    unpaid_days: int
    unpaid_months: Decimal
    formula_used: str
    legal_basis: str


def compute_salary_arrears(inp: SalaryArrearsInput) -> SalaryArrearsResult:
    """Compute salary arrears for an unpaid period.
    Formula: monthly_salary × (days_unpaid / 30) — rounded to nearest rupee.
    For daily-wage workers: daily_wage × days_unpaid.
    """
    if inp.unpaid_period_end < inp.unpaid_period_start:
        raise ValueError('End date must be after start date')
    days_unpaid = (inp.unpaid_period_end - inp.unpaid_period_start).days + 1
    if inp.daily_wage and inp.daily_wage > 0:
        amount = inp.daily_wage * Decimal(days_unpaid)
        formula = f'daily_wage({inp.daily_wage}) × days({days_unpaid})'
    else:
        # Pro-rata monthly salary
        amount = (inp.monthly_salary * Decimal(days_unpaid)) / Decimal(30)
        formula = f'monthly_salary({inp.monthly_salary}) × (days_unpaid({days_unpaid}) / 30)'
    amount = amount.quantize(Decimal('0.01'))
    months = (Decimal(days_unpaid) / Decimal(30)).quantize(Decimal('0.01'))
    return SalaryArrearsResult(
        computed_amount=amount,
        unpaid_days=days_unpaid,
        unpaid_months=months,
        formula_used=formula,
        legal_basis='Payment of Wages Act 1936, Sec 4; Minimum Wages Act 1948',
    )


# ---------------------------------------------------------------------------
# Overtime
# ---------------------------------------------------------------------------
@dataclass
class OvertimeInput:
    normal_rate_per_hour: Decimal  # daily_wage / 8 typically
    overtime_hours: Decimal
    multiplier: Decimal = Decimal('2.0')  # Factories Act Sec 59 = 2x


@dataclass
class OvertimeResult:
    computed_amount: Decimal
    overtime_hours: Decimal
    rate_per_hour: Decimal
    multiplier: Decimal
    formula_used: str
    legal_basis: str


def compute_overtime_pay(inp: OvertimeInput) -> OvertimeResult:
    """Overtime = normal_rate × multiplier × hours.
    Per Factories Act 1948 Sec 59: multiplier is 2 (twice the ordinary rate of wages).
    """
    rate = (inp.normal_rate_per_hour * inp.multiplier).quantize(Decimal('0.01'))
    amount = (rate * inp.overtime_hours).quantize(Decimal('0.01'))
    formula = f'normal_rate({inp.normal_rate_per_hour}) × multiplier({inp.multiplier}) × hours({inp.overtime_hours})'
    return OvertimeResult(
        computed_amount=amount,
        overtime_hours=inp.overtime_hours,
        rate_per_hour=rate,
        multiplier=inp.multiplier,
        formula_used=formula,
        legal_basis='Factories Act 1948, Sec 59 (overtime at twice the ordinary rate)',
    )


# ---------------------------------------------------------------------------
# Gratuity
# ---------------------------------------------------------------------------
@dataclass
class GratuityInput:
    last_drawn_basic_plus_da: Decimal  # monthly basic + dearness allowance
    years_of_service: Decimal  # can be fractional (>= 6 months counts as 1 year)
    is_covered_organisation: bool = True  # 10+ employees organisation


@dataclass
class GratuityResult:
    computed_amount: Decimal
    years_of_service: Decimal
    fifteen_days_wages: Decimal
    formula_used: str
    legal_basis: str
    eligibility_note: str


def compute_gratuity(inp: GratuityInput) -> GratuityResult:
    """Gratuity per Payment of Gratuity Act 1972 Sec 4(2):
    G = last_drawn (basic + DA) × (15/26) × years_of_service

    Rationale: 15 days wages for every completed year; divide by 26 (working days
    in a month, excluding Sundays) to convert monthly salary to daily wage.

    Eligibility: 5+ years continuous service (or 4 yrs + 240 days).
    Cap: ₹20 lakh statutory (organisations may pay more).
    """
    if inp.years_of_service < Decimal('5'):
        return GratuityResult(
            computed_amount=Decimal('0'),
            years_of_service=inp.years_of_service,
            fifteen_days_wages=Decimal('0'),
            formula_used='N/A — not eligible',
            legal_basis='Payment of Gratuity Act 1972, Sec 4(1)(a) requires 5 years continuous service',
            eligibility_note='Customer has less than 5 years service. Not eligible. Check 240-day rule (Sec 4(1)(a) proviso) if 4+ years.',
        )
    # Do NOT round intermediate values — only final amount
    daily_wage = inp.last_drawn_basic_plus_da / Decimal('26')
    fifteen_days = daily_wage * Decimal('15')
    gratuity = (fifteen_days * inp.years_of_service).quantize(Decimal('0.01'))
    statutory_cap = Decimal('2000000')
    capped = gratuity > statutory_cap
    final = min(gratuity, statutory_cap)
    formula = (f'last_drawn_basic_da({inp.last_drawn_basic_plus_da}) × (15/26) × '
               f'years({inp.years_of_service}) = {gratuity}'
               + (f' [capped at ₹20 lakh statutory limit]' if capped else ''))
    return GratuityResult(
        computed_amount=final,
        years_of_service=inp.years_of_service,
        fifteen_days_wages=fifteen_days.quantize(Decimal('0.01')),
        formula_used=formula,
        legal_basis='Payment of Gratuity Act 1972, Sec 4(2)',
        eligibility_note='Cap applied' if capped else 'Within statutory cap',
    )


# ---------------------------------------------------------------------------
# Leave encashment
# ---------------------------------------------------------------------------
@dataclass
class LeaveEncashmentInput:
    monthly_basic: Decimal
    earned_leave_balance: Decimal  # in days
    is_govt_employee: bool = False


@dataclass
class LeaveEncashmentResult:
    computed_amount: Decimal
    daily_wage: Decimal
    leave_days: Decimal
    formula_used: str
    legal_basis: str


def compute_leave_encashment(inp: LeaveEncashmentInput) -> LeaveEncashmentResult:
    """Leave encashment = daily wage × leave_days.
    Daily wage = monthly_basic / 30 (private sector) or / 26 (Factories Act convention).
    Government employees: tax-exempt up to ₹25 lakh (Sec 10(10AA)(i)).
    Private employees: tax-exempt only on retirement, up to ₹3 lakh (Sec 10(10AA)(ii)).
    """
    daily_wage = (inp.monthly_basic / Decimal('30')).quantize(Decimal('0.01'))
    amount = (daily_wage * inp.earned_leave_balance).quantize(Decimal('0.01'))
    formula = f'(monthly_basic({inp.monthly_basic}) / 30) × leave_days({inp.earned_leave_balance})'
    return LeaveEncashmentResult(
        computed_amount=amount,
        daily_wage=daily_wage,
        leave_days=inp.earned_leave_balance,
        formula_used=formula,
        legal_basis='Factories Act 1948 Sec 79; Income Tax Sec 10(10AA) for tax treatment',
    )


# ---------------------------------------------------------------------------
# Full & Final settlement
# ---------------------------------------------------------------------------
@dataclass
class FullFinalInput:
    salary_arrears: Decimal
    overtime_pay: Decimal
    gratuity: Decimal
    leave_encashment: Decimal
    bonus_payable: Decimal
    notice_period_payable: Decimal  # If employer didn't allow notice period
    reimbursements_pending: Decimal
    deductions_authorised: Decimal  # customer-agreed deductions (PF loan etc.)
    deductions_disputed: Decimal = Decimal('0')  # customer-disputed deductions


@dataclass
class FullFinalResult:
    gross_payable: Decimal
    total_deductions: Decimal
    net_payable: Decimal
    components: dict
    formula_used: str
    legal_basis: str


def compute_full_final_settlement(inp: FullFinalInput) -> FullFinalResult:
    """F&F = salary arrears + overtime + gratuity + leave encashment + bonus
    + notice_period_payable + reimbursements - authorised_deductions.
    Disputed deductions are flagged for separate dispute — not auto-deducted.
    """
    gross = (
        inp.salary_arrears + inp.overtime_pay + inp.gratuity +
        inp.leave_encashment + inp.bonus_payable +
        inp.notice_period_payable + inp.reimbursements_pending
    ).quantize(Decimal('0.01'))
    deductions = inp.deductions_authorised.quantize(Decimal('0.01'))
    net = (gross - deductions).quantize(Decimal('0.01'))
    components = {
        'salary_arrears': str(inp.salary_arrears),
        'overtime_pay': str(inp.overtime_pay),
        'gratuity': str(inp.gratuity),
        'leave_encashment': str(inp.leave_encashment),
        'bonus': str(inp.bonus_payable),
        'notice_period': str(inp.notice_period_payable),
        'reimbursements': str(inp.reimbursements_pending),
        'authorised_deductions': str(deductions),
        'disputed_deductions': str(inp.deductions_disputed),
    }
    formula = ('salary_arrears + overtime + gratuity + leave_encashment + bonus + '
               'notice_period + reimbursements - authorised_deductions')
    return FullFinalResult(
        gross_payable=gross,
        total_deductions=deductions,
        net_payable=net,
        components=components,
        formula_used=formula,
        legal_basis='Industrial Disputes Act 1947 Sec 19; Payment of Wages Act 1936',
    )
