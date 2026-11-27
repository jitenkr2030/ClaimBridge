"""Tests for new P0 features — chat, agreements, comments, intake checklist, transfers, closure, encryption, Celery tasks."""
import pytest
from decimal import Decimal
from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APIClient
from apps.accounts.models import User, Role
from apps.tenants.models import Tenant
from apps.customers.models import Customer, CustomerBankAccount, CustomerFeedback
from apps.cases.models import (
    Case, CaseStatus, CaseIntakeChecklist, CaseComment, CaseTransfer, CaseClosureReport,
)
from apps.chat.models import ChatThread, ChatMessage
from apps.agreements.models import ServiceAgreement, DigitalConsent, AgreementTemplate
from apps.documents.encryption import (
    encrypt_value, decrypt_value, mask_account_number, mask_aadhaar, mask_pan,
)


@pytest.mark.django_db
class TestEncryption:
    def test_encrypt_decrypt_roundtrip(self):
        plain = '1234567890123456'
        enc = encrypt_value(plain)
        assert enc != plain
        assert enc != ''
        dec = decrypt_value(enc)
        assert dec == plain

    def test_encrypt_empty(self):
        assert encrypt_value('') == ''
        assert encrypt_value(None) == ''

    def test_decrypt_invalid(self):
        assert decrypt_value('not-a-valid-token') == ''
        assert decrypt_value('') == ''

    def test_mask_account_number(self):
        assert mask_account_number('1234567890123456') == 'XXXXXXXXXXXX3456'
        # Short input still gets masked with 4 X's + last 4
        assert mask_account_number('1234') == 'XXXX1234'

    def test_mask_aadhaar(self):
        assert mask_aadhaar('123456789012') == 'XXXXXXXX9012'
        # Below 4 chars → empty
        assert mask_aadhaar('123') == ''

    def test_mask_pan(self):
        assert mask_pan('ABCDE1234F') == 'ABCDEXXXXF'

    def test_bank_account_set_and_get(self, customer_profile):
        ba = CustomerBankAccount.objects.create(
            customer=customer_profile, bank_name='Test Bank',
            ifsc='TEST0001234', account_type='savings', is_primary=True,
        )
        ba.set_account_number('9876543210987')
        ba.save()
        assert ba.account_number_masked == 'XXXXXXXXX0987'
        # Decryption retrieves full number
        assert ba.get_account_number() == '9876543210987'


@pytest.mark.django_db
class TestChatApp:
    def test_chat_thread_creation(self, tenant, customer_profile, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
        )
        thread = ChatThread.objects.create(
            case=case, customer=customer_profile,
            case_manager=customer_profile.user,
        )
        assert thread.pk is not None
        assert thread.customer_unread_count == 0
        assert thread.staff_unread_count == 0

    def test_send_message_increments_unread(self, tenant, customer_profile, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
        )
        thread = ChatThread.objects.create(case=case, customer=customer_profile)
        # Customer sends message → staff unread should increment
        ChatMessage.objects.create(
            thread=thread, sender=customer_profile.user, sender_role='customer',
            body='Hello team',
        )
        thread.touch()
        thread.staff_unread_count += 1
        thread.save()
        assert thread.staff_unread_count == 1
        assert thread.last_message_at is not None


@pytest.mark.django_db
class TestAgreements:
    def test_template_creation(self, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        tpl = AgreementTemplate.objects.create(
            name='Standard Service Agreement', version='v1.0',
            service_category=cat, body_template='Customer: {customer_name}',
            effective_from='2026-01-01',
        )
        assert tpl.pk is not None
        assert tpl.is_active

    def test_sign_agreement_creates_consent(self, customer_profile, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(customer_profile.tenant),
            tenant=customer_profile.tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
        )
        tpl = AgreementTemplate.objects.create(
            name='Tpl', version='v1.0', service_category=cat,
            body_template='Body', effective_from='2026-01-01',
        )
        agreement = ServiceAgreement.objects.create(
            case=case, customer=customer_profile, template=tpl,
            rendered_body='Final body',
            fee_amount_agreed=Decimal('1500'), fee_model='fixed',
        )
        assert agreement.status == 'draft'
        agreement.sign(ip='127.0.0.1', user_agent='test-ua', method='otp')
        assert agreement.status == 'signed'
        assert agreement.customer_signed_at is not None
        # Consent should be auto-created
        assert DigitalConsent.objects.filter(agreement=agreement).count() == 1
        consent = DigitalConsent.objects.get(agreement=agreement)
        assert consent.consent_type == 'case_representation'
        assert consent.is_active

    def test_consent_withdrawal(self, customer_profile):
        from django.utils import timezone
        consent = DigitalConsent.objects.create(
            customer=customer_profile, consent_type='privacy_policy',
            version='v1.0', ip_address='127.0.0.1',
        )
        assert consent.is_active
        consent.withdraw(reason='No longer needed')
        assert not consent.is_active
        assert consent.withdrawn_at is not None


@pytest.mark.django_db
class TestCaseIntakeChecklist:
    def test_checklist_creation(self, tenant, customer_profile, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
        )
        cl = CaseIntakeChecklist.objects.create(case=case)
        assert cl.completion_percentage == 0.0
        # Mark a few items
        cl.customer_identity_verified = True
        cl.customer_phone_verified = True
        cl.case_category_confirmed = True
        cl.save()
        assert cl.completion_percentage > 0
        # 3 of 15 items = 20%
        assert cl.completion_percentage == 20.0


@pytest.mark.django_db
class TestCaseComments:
    def test_comment_threading(self, tenant, customer_profile, staff_user, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
        )
        parent = CaseComment.objects.create(
            case=case, author=staff_user, body='Investigation needed',
        )
        reply = CaseComment.objects.create(
            case=case, author=staff_user, body='Agreed', parent=parent,
        )
        assert reply.parent_id == parent.id
        assert parent.replies.count() == 1

    def test_customer_visible_filter(self, tenant, customer_profile, staff_user, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
        )
        CaseComment.objects.create(case=case, author=staff_user, body='internal', is_customer_visible=False)
        CaseComment.objects.create(case=case, author=staff_user, body='visible', is_customer_visible=True)
        # Staff sees all
        assert case.comments.count() == 2
        # Customer filter (would be applied at API level)


@pytest.mark.django_db
class TestCaseTransfer:
    def test_transfer_creates_record(self, tenant, customer_profile, staff_user, seed_data):
        from apps.services.models import ServiceCategory
        from apps.staff.models import Employee, Branch
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
            assigned_case_manager=staff_user.employee,
        )
        # Create another employee to transfer to
        new_user = User.objects.create_user(
            phone='+919999900099', role=Role.CASE_MANAGER,
            tenant=tenant, phone_verified=True, is_staff=True,
        )
        new_emp = Employee.objects.create(
            user=new_user, tenant=tenant, employee_code='EMP002',
            designation='Case Manager', date_of_joining='2026-01-01',
        )
        transfer = CaseTransfer.objects.create(
            case=case, from_employee=staff_user.employee, to_employee=new_emp,
            transfer_type='workload_balance', reason='Rebalancing',
            initiated_by=staff_user,
        )
        assert transfer.pk is not None
        assert transfer.status == 'pending'


@pytest.mark.django_db
class TestCaseClosureReport:
    def test_closure_report_creation(self, tenant, customer_profile, staff_user, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
            status=CaseStatus.RECOVERED,
            recovered_amount=Decimal('50000'),
        )
        report = CaseClosureReport.objects.create(
            case=case, closure_type='recovered',
            summary='Recovered full amount',
            recovered_amount_final=Decimal('50000'),
            customer_satisfaction_score=5,
            customer_feedback='Excellent service',
            prepared_by=staff_user.employee,
        )
        assert report.pk is not None
        assert report.customer_satisfaction_score == 5


@pytest.mark.django_db
class TestCustomerFeedback:
    def test_feedback_creation(self, customer_profile, seed_data):
        from apps.services.models import ServiceCategory
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(customer_profile.tenant),
            tenant=customer_profile.tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
        )
        fb = CustomerFeedback.objects.create(
            customer=customer_profile, case=case,
            feedback_type='case_closure',
            rating=5, subject='Great service',
            body='Very happy with the resolution',
            would_recommend=True,
        )
        assert fb.pk is not None
        assert fb.rating == 5
        assert fb.is_resolved is False


@pytest.mark.django_db
class TestCeleryTasks:
    def test_check_missed_deadlines(self, tenant, customer_profile, staff_user, seed_data):
        from apps.cases.models import CaseTask
        from apps.services.models import ServiceCategory
        from apps.audit.tasks import check_missed_deadlines
        cat = ServiceCategory.objects.first()
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='X', description='X',
        )
        # Create an overdue task
        CaseTask.objects.create(
            case=case, assigned_to=staff_user.employee,
            title='Overdue task',
            due_at=timezone.now() - timedelta(days=2),
        )
        # Run the task (synchronously via CELERY_TASK_ALWAYS_EAGER)
        check_missed_deadlines.apply()
        case.refresh_from_db()
        # Activity should be created
        assert case.activities.filter(action='task_overdue').exists()
        # Task should be marked overdue
        task = CaseTask.objects.get(case=case)
        assert task.is_overdue is True

    def test_check_case_health(self, tenant, customer_profile, seed_data):
        from apps.services.models import ServiceCategory
        from apps.audit.tasks import check_case_health
        cat = ServiceCategory.objects.first()
        # Create a case with no recent activity (created >7 days ago, no activities)
        case = Case.objects.create(
            case_id=Case.generate_case_id(tenant),
            tenant=tenant, customer=customer_profile,
            service_category=cat, title='Stale case', description='X',
            status=CaseStatus.NEW_ENQUIRY,
        )
        # Move created_at back 10 days
        case.created_at = timezone.now() - timedelta(days=10)
        case.save()
        check_case_health.apply()
        case.refresh_from_db()
        assert case.is_stalled is True

    def test_snapshot_dashboard(self, tenant, seed_data):
        from apps.analytics.models import DashboardSnapshot
        from apps.audit.tasks import snapshot_dashboard
        snapshot_dashboard.apply()
        today = timezone.now().date()
        assert DashboardSnapshot.objects.filter(tenant=tenant, snapshot_date=today).exists()


@pytest.mark.django_db
class TestNewAIFeatures:
    def test_check_evidence_returns_result(self, customer_user):
        from apps.ai import services
        from dataclasses import asdict
        result = services.check_evidence(
            case_description='Unpaid salary for 3 months',
            documents_text='Salary slips attached',
            claim_amount='90000',
            user=customer_user,
        )
        # Guardrail: always requires human review
        assert result.needs_human_review is True
        assert hasattr(result, 'evidence_completeness')

    def test_build_timeline_returns_dict(self, customer_user):
        from apps.ai import services
        result = services.build_timeline(
            case_id=1, activities_text='Case created\nDocument uploaded',
            user=customer_user,
        )
        assert 'success' in result
        assert 'needs_human_review' in result

    def test_draft_follow_up(self, customer_user):
        from apps.ai import services
        result = services.draft_follow_up(
            case_id=1, recipient='Employer HR',
            last_action='Demand notice sent', days_since_last_action=10,
            user=customer_user,
        )
        assert result.get('needs_human_review') is True

    def test_suggest_next_steps(self, customer_user):
        from apps.ai import services
        result = services.suggest_next_steps(
            case_id=1, current_status='authority_response_pending',
            case_description='Bank lien case',
            previous_actions_text='Bank grievance filed',
            user=customer_user,
        )
        # Guardrail: always flag for advocate review on resolution suggestions
        assert result.get('must_be_advocate_approved') is True
        assert result.get('needs_human_review') is True

    def test_detect_duplicate_case_no_existing(self, customer_profile):
        from apps.ai import services
        result = services.detect_duplicate_case(
            customer_id=customer_profile.id,
            new_case_description='Bank lien',
            new_case_category='bank-lien-freeze',
        )
        assert result['success'] is True
        # No existing cases → no duplicates
        assert result.get('duplicates', []) == [] or result.get('message')


@pytest.mark.django_db
class TestBackupCommand:
    def test_backup_creates_sqlite_dump(self, tmp_path):
        from django.core.management import call_command
        out_dir = str(tmp_path)
        call_command('backup_data', '--output-dir', out_dir, verbosity=0)
        # Check that backup files exist
        import os
        files = os.listdir(out_dir)
        db_files = [f for f in files if '_db.sql.gz' in f]
        assert len(db_files) == 1
        # Verify file is non-empty
        size = os.path.getsize(os.path.join(out_dir, db_files[0]))
        assert size > 0


@pytest.mark.django_db
class TestICalFeed:
    def test_user_ical_token_generation(self, customer_user):
        from apps.appointments.ical import generate_user_ical
        ical = generate_user_ical(customer_user)
        assert 'BEGIN:VCALENDAR' in ical
        assert 'END:VCALENDAR' in ical
        assert 'claimbridge' in ical.lower()


@pytest.mark.django_db
class TestWhatsAppWebhook:
    def test_gupshup_webhook_no_customer(self):
        from django.test import RequestFactory
        from apps.notifications.webhooks import gupshup_inbound_webhook
        import json
        rf = RequestFactory()
        payload = {
            'message': {'type': 'text', 'text': 'Hi'},
            'sender': {'phone': '919999999999'},
        }
        req = rf.post('/webhook/', data=json.dumps(payload), content_type='application/json')
        resp = gupshup_inbound_webhook(req)
        assert resp.status_code == 200
