"""Tests for labour claims calculators."""
import pytest
from decimal import Decimal
from datetime import date
from apps.labour_claims import calculators


class TestSalaryArrears:
    def test_monthly_salary_pro_rata(self):
        inp = calculators.SalaryArrearsInput(
            monthly_salary=Decimal('30000'),
            unpaid_period_start=date(2026, 1, 1),
            unpaid_period_end=date(2026, 1, 31),
        )
        res = calculators.compute_salary_arrears(inp)
        assert res.unpaid_days == 31
        assert res.computed_amount == Decimal('31000.00')  # 30000 × 31/30

    def test_partial_month(self):
        inp = calculators.SalaryArrearsInput(
            monthly_salary=Decimal('30000'),
            unpaid_period_start=date(2026, 2, 1),
            unpaid_period_end=date(2026, 2, 14),
        )
        res = calculators.compute_salary_arrears(inp)
        assert res.unpaid_days == 14
        # 30000 × 14/30 = 14000
        assert res.computed_amount == Decimal('14000.00')

    def test_daily_wage_worker(self):
        inp = calculators.SalaryArrearsInput(
            monthly_salary=Decimal('0'),
            daily_wage=Decimal('500'),
            unpaid_period_start=date(2026, 1, 1),
            unpaid_period_end=date(2026, 1, 10),
        )
        res = calculators.compute_salary_arrears(inp)
        assert res.computed_amount == Decimal('5000.00')

    def test_end_before_start_raises(self):
        inp = calculators.SalaryArrearsInput(
            monthly_salary=Decimal('30000'),
            unpaid_period_start=date(2026, 1, 31),
            unpaid_period_end=date(2026, 1, 1),
        )
        with pytest.raises(ValueError):
            calculators.compute_salary_arrears(inp)


class TestOvertime:
    def test_factories_act_2x(self):
        inp = calculators.OvertimeInput(
            normal_rate_per_hour=Decimal('50'),
            overtime_hours=Decimal('10'),
        )
        res = calculators.compute_overtime_pay(inp)
        # 50 × 2 × 10 = 1000
        assert res.computed_amount == Decimal('1000.00')
        assert res.multiplier == Decimal('2.0')

    def test_custom_multiplier(self):
        inp = calculators.OvertimeInput(
            normal_rate_per_hour=Decimal('100'),
            overtime_hours=Decimal('20'),
            multiplier=Decimal('1.5'),
        )
        res = calculators.compute_overtime_pay(inp)
        # 100 × 1.5 × 20 = 3000
        assert res.computed_amount == Decimal('3000.00')


class TestGratuity:
    def test_eligible_5_years(self):
        inp = calculators.GratuityInput(
            last_drawn_basic_plus_da=Decimal('50000'),
            years_of_service=Decimal('6'),
        )
        res = calculators.compute_gratuity(inp)
        # 50000 / 26 × 15 × 6 = 173076.92
        assert res.computed_amount == Decimal('173076.92')
        assert res.years_of_service == Decimal('6')

    def test_not_eligible_under_5_years(self):
        inp = calculators.GratuityInput(
            last_drawn_basic_plus_da=Decimal('50000'),
            years_of_service=Decimal('3'),
        )
        res = calculators.compute_gratuity(inp)
        assert res.computed_amount == Decimal('0')
        assert 'not eligible' in res.eligibility_note.lower()

    def test_statutory_cap_applied(self):
        inp = calculators.GratuityInput(
            last_drawn_basic_plus_da=Decimal('500000'),  # very high salary
            years_of_service=Decimal('20'),
        )
        res = calculators.compute_gratuity(inp)
        # Without cap: 500000/26 × 15 × 20 = 5,769,230
        # With cap: 2,000,000
        assert res.computed_amount == Decimal('2000000')
        assert 'cap' in res.eligibility_note.lower() or 'cap' in res.formula_used.lower()

    def test_exactly_5_years(self):
        inp = calculators.GratuityInput(
            last_drawn_basic_plus_da=Decimal('30000'),
            years_of_service=Decimal('5'),
        )
        res = calculators.compute_gratuity(inp)
        # 30000/26 × 15 × 5 = 86538.46
        assert res.computed_amount == Decimal('86538.46')


class TestLeaveEncashment:
    def test_basic_calculation(self):
        inp = calculators.LeaveEncashmentInput(
            monthly_basic=Decimal('30000'),
            earned_leave_balance=Decimal('30'),
        )
        res = calculators.compute_leave_encashment(inp)
        # (30000 / 30) × 30 = 30000
        assert res.computed_amount == Decimal('30000.00')


class TestFullFinalSettlement:
    def test_simple(self):
        inp = calculators.FullFinalInput(
            salary_arrears=Decimal('60000'),
            overtime_pay=Decimal('5000'),
            gratuity=Decimal('86538.46'),
            leave_encashment=Decimal('15000'),
            bonus_payable=Decimal('8000'),
            notice_period_payable=Decimal('30000'),
            reimbursements_pending=Decimal('2000'),
            deductions_authorised=Decimal('5000'),
        )
        res = calculators.compute_full_final_settlement(inp)
        # Gross = 60000 + 5000 + 86538.46 + 15000 + 8000 + 30000 + 2000 = 206538.46
        assert res.gross_payable == Decimal('206538.46')
        assert res.total_deductions == Decimal('5000.00')
        assert res.net_payable == Decimal('201538.46')

    def test_disputed_deductions_not_auto_subtracted(self):
        inp = calculators.FullFinalInput(
            salary_arrears=Decimal('50000'),
            overtime_pay=Decimal('0'),
            gratuity=Decimal('0'),
            leave_encashment=Decimal('0'),
            bonus_payable=Decimal('0'),
            notice_period_payable=Decimal('0'),
            reimbursements_pending=Decimal('0'),
            deductions_authorised=Decimal('0'),
            deductions_disputed=Decimal('10000'),
        )
        res = calculators.compute_full_final_settlement(inp)
        # Net should equal gross because disputed deductions are NOT auto-subtracted
        assert res.net_payable == res.gross_payable == Decimal('50000.00')
        assert res.components['disputed_deductions'] == '10000'
