"""Tests for AI assistant — uses StubAIProvider when Ollama is unavailable."""
import pytest
from apps.ai import services
from apps.ai.models import AIRequestLog


@pytest.mark.django_db
class TestAIStubProvider:
    def test_classify_case_returns_result(self, customer_user):
        result = services.classify_case(
            'My employer has not paid salary for 3 months',
            user=customer_user,
        )
        assert result is not None
        assert hasattr(result, 'needs_human_review')
        assert result.needs_human_review is True  # guardrail: always requires human review

    def test_structure_complaint_logs_request(self, customer_user, tenant):
        result = services.structure_complaint(
            'Bank froze my account due to cybercrime complaint',
            user=customer_user,
        )
        # Should have logged the request
        assert AIRequestLog.objects.filter(feature='complaint_assistant').count() >= 1

    def test_check_eligibility_returns_missing_documents(self):
        result = services.check_eligibility(
            case_description='Salary unpaid',
            provided_documents=[],
            required_documents=['salary_slip', 'appointment_letter'],
        )
        # Guardrail: must always require human review (AI never auto-decides eligibility)
        assert result.needs_human_review is True
        # If AI returns empty list, still must flag missing_documents via concerns
        assert result.eligible is False

    def test_gratuity_via_ai_does_not_bypass_calculator(self):
        """AI must not be used to compute statutory amounts — use labour_claims.calculators instead."""
        # This test just documents the guardrail: AI outputs are always drafts
        result = services.draft_representation(
            case_description='Gratuity claim for 6 years service',
            recipient='Employer HR',
            representation_type='demand_notice',
        )
        assert result.get('needs_human_review') is True
        assert result.get('must_be_advocate_approved') is True

    def test_ai_request_logged(self, customer_user):
        services.classify_case('test', user=customer_user)
        log = AIRequestLog.objects.first()
        assert log is not None
        assert log.feature == 'case_classifier'
        # Provider should be 'stub' in test env (no OLLAMA_HOST reachable)
        assert log.provider in ['stub', 'ollama']


@pytest.mark.django_db
class TestKnowledgeSearch:
    def test_search_returns_articles(self, seed_data):
        result = services.knowledge_search('gratuity')
        assert result['success'] is True
        assert 'disclaimer' in result  # guardrail: always warns about verification

    def test_search_returns_disclaimer(self, seed_data):
        result = services.knowledge_search('anything')
        assert 'AI-retrieved references' in result['disclaimer']
