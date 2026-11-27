"""Tests for case lifecycle engine."""
import pytest
from decimal import Decimal
from apps.cases.models import (
    Case, CaseActivity, CaseStatus, CasePriority, ALLOWED_TRANSITIONS,
)


@pytest.mark.django_db
class TestCaseModel:
    def test_generate_case_id_format(self, tenant):
        from django.utils import timezone
        year = timezone.now().year
        cid = Case.generate_case_id(tenant)
        assert cid.startswith(f'CB-{year}-')
        assert len(cid) == len(f'CB-{year}-00001')

    def test_generate_case_id_increments(self, tenant, customer_profile, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case1 = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='Test Case 1', description='desc',
        )
        case2_id = Case.generate_case_id(tenant)
        seq1 = int(case1.case_id[-5:])
        seq2 = int(case2_id[-5:])
        assert seq2 == seq1 + 1

    def test_case_creation(self, tenant, customer_profile, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='Salary Recovery',
            description='Unpaid salary for 3 months',
            claimed_amount=Decimal('45000.00'),
            institution='Test Employer Pvt Ltd',
        )
        assert case.pk is not None
        assert case.status == CaseStatus.NEW_ENQUIRY
        assert case.is_open
        assert case.claimed_amount == Decimal('45000.00')


@pytest.mark.django_db
class TestCaseTransitions:
    def test_valid_transition(self, tenant, customer_profile, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
        )
        assert case.can_transition_to(CaseStatus.CUSTOMER_VERIFICATION)
        case.transition_to(CaseStatus.CUSTOMER_VERIFICATION, actor=None, reason='OTP verified')
        assert case.status == CaseStatus.CUSTOMER_VERIFICATION
        # Activity logged
        assert case.activities.filter(action='status_transition').count() == 1

    def test_invalid_transition(self, tenant, customer_profile, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
        )
        # NEW_ENQUIRY cannot directly go to COMPLAINT_SUBMITTED
        assert not case.can_transition_to(CaseStatus.COMPLAINT_SUBMITTED)
        with pytest.raises(ValueError):
            case.transition_to(CaseStatus.COMPLAINT_SUBMITTED)

    def test_full_lifecycle(self, tenant, customer_profile, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
        )
        # Walk the full lifecycle
        for next_status in [
            CaseStatus.CUSTOMER_VERIFICATION,
            CaseStatus.CASE_INVESTIGATION,
            CaseStatus.ELIGIBILITY_ASSESSMENT,
            CaseStatus.SERVICE_AGREEMENT,
            CaseStatus.DOCUMENTS_COLLECTED,
            CaseStatus.CASE_PREPARATION,
            CaseStatus.COMPLAINT_SUBMITTED,
            CaseStatus.AUTHORITY_RESPONSE_PENDING,
            CaseStatus.FOLLOW_UP,
            CaseStatus.SETTLED,
            CaseStatus.RECOVERED,
            CaseStatus.CLOSED,
        ]:
            case.transition_to(next_status, reason='progress')
            assert case.status == next_status
        # Milestone timestamps set
        assert case.registered_at is not None
        assert case.accepted_at is not None
        assert case.submitted_at is not None
        assert case.resolved_at is not None
        assert case.closed_at is not None


@pytest.mark.django_db
class TestCaseFinancials:
    def test_update_financials(self, tenant, customer_profile, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
            claimed_amount=Decimal('100000'),
            recovered_amount=Decimal('25000'),
        )
        case.update_financials()
        assert case.outstanding_amount == Decimal('75000')
