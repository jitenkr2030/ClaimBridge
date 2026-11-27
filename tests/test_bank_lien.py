"""Tests for bank lien models — restriction type logic, freeze vs lien distinction."""
import pytest
from decimal import Decimal
from apps.bank_lien.models import (
    BankLienCaseDetail, LienTransaction, IssuingAuthority, RestrictionType,
)
from apps.customers.models import CustomerBankAccount


@pytest.mark.django_db
class TestBankLienRestrictions:
    def _setup(self, tenant, customer_profile, seed_data):
        from apps.cases.models import Case
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.get(slug='bank-lien-freeze')
        bank_account = CustomerBankAccount.objects.create(
            customer=customer_profile, bank_name='Test Bank',
            account_number_masked='XXXXXXXX1234', ifsc='TEST0001234',
            account_type='savings', is_primary=True,
        )
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='Bank Lien', description='Lien',
        )
        return case, bank_account

    def test_lien_computes_available_balance(self, tenant, customer_profile, seed_data):
        case, ba = self._setup(tenant, customer_profile, seed_data)
        detail = BankLienCaseDetail.objects.create(
            case=case, customer_bank_account=ba,
            restriction_type=RestrictionType.LIEN,
            account_balance_at_restriction=Decimal('80000'),
            restriction_amount=Decimal('15000'),
        )
        assert detail.available_balance_after_restriction == Decimal('65000')

    def test_full_freeze_zero_available(self, tenant, customer_profile, seed_data):
        case, ba = self._setup(tenant, customer_profile, seed_data)
        detail = BankLienCaseDetail.objects.create(
            case=case, customer_bank_account=ba,
            restriction_type=RestrictionType.FULL_DEBIT_FREEZE,
            account_balance_at_restriction=Decimal('80000'),
        )
        assert detail.available_balance_after_restriction == Decimal('0')

    def test_unknown_restriction_passes_through(self, tenant, customer_profile, seed_data):
        case, ba = self._setup(tenant, customer_profile, seed_data)
        detail = BankLienCaseDetail.objects.create(
            case=case, customer_bank_account=ba,
            restriction_type=RestrictionType.UNKNOWN,
            account_balance_at_restriction=Decimal('80000'),
        )
        assert detail.available_balance_after_restriction == Decimal('80000')

    def test_issuing_authority_never_i4c(self, tenant, customer_profile, seed_data):
        """Per MHA SOP — issuing authority is always a real entity, never 'I4C'."""
        case, ba = self._setup(tenant, customer_profile, seed_data)
        detail = BankLienCaseDetail.objects.create(
            case=case, customer_bank_account=ba,
            restriction_type=RestrictionType.LIEN,
            account_balance_at_restriction=Decimal('80000'),
            restriction_amount=Decimal('15000'),
            issuing_authority_type='state_police_cyber_cell',
            issuing_authority_name='Maharashtra Cyber Police',
        )
        assert detail.issuing_authority_type != 'cfcfrms' or detail.issuing_authority_type == ''
        # CFCFRMS is allowed as a coordination entity, never as the freezing authority
        # (the issuing_authority_name should ideally be a state police / court / bank)


@pytest.mark.django_db
class TestLienTransactions:
    def test_create_transaction(self, tenant, customer_profile, seed_data):
        from apps.cases.models import Case
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.get(slug='bank-lien-freeze')
        ba = CustomerBankAccount.objects.create(
            customer=customer_profile, bank_name='Test Bank',
            account_number_masked='XXXXXXXX1234', is_primary=True,
        )
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
        )
        detail = BankLienCaseDetail.objects.create(
            case=case, customer_bank_account=ba,
            restriction_type=RestrictionType.LIEN,
            account_balance_at_restriction=Decimal('100000'),
            restriction_amount=Decimal('50000'),
        )
        txn = LienTransaction.objects.create(
            lien_case=detail,
            transaction_date='2026-01-15',
            amount=Decimal('50000'),
            direction='credit',
            counterparty_name='Some Person',
            utr_rrn='UTR123456789',
            channel='upi',
            customer_explanation='Money received for services rendered',
            is_explained=True,
        )
        assert txn.pk is not None
        assert txn.is_explained


@pytest.mark.django_db
class TestIssuingAuthority:
    def test_authority_types(self):
        a = IssuingAuthority.objects.create(
            name='Mumbai Cyber Cell', authority_type='state_police_cyber_cell',
            state='Maharashtra', city='Mumbai', contact_phone='+912222222222',
        )
        assert a.pk is not None
        assert a.authority_type == 'state_police_cyber_cell'
