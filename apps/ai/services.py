"""
AI Assistant features — concrete implementations using the provider abstraction.

Each function returns structured output for human review.
All outputs include a confidence score + must-have-review flag.
"""
import json
import logging
from dataclasses import dataclass, asdict
from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from .models import AIRequestLog, KnowledgeArticle, get_ai_provider, AIResponse

log = logging.getLogger(__name__)


GUARDRAIL_PREAMBLE = """You are ClaimBridge Assistant, an AI helping Indian case managers handle
complaint and recovery cases. STRICT RULES:
1. You DO NOT decide whether a customer is entitled to money.
2. You DO NOT file legal claims — humans do that after review.
3. You DO NOT fabricate laws, citations, or facts. If unsure, say "needs human verification".
4. All your outputs are DRAFTS for human review.
5. You treat customers respectfully regardless of income, gender, religion, or caste.
6. You maintain confidentiality of all case data.
"""


@dataclass
class ClassificationResult:
    category: str
    subcategory: str
    confidence: float
    reasoning: str
    needs_human_review: bool


@dataclass
class EligibilityResult:
    eligible: bool
    missing_documents: list
    missing_information: list
    concerns: list
    confidence: float
    needs_human_review: bool


@dataclass
class RiskAssessment:
    risk_score: float
    flags: list
    reasoning: str
    needs_human_review: bool


# ---------------------------------------------------------------------------
# AI Complaint Assistant — converts free-text into structured complaint
# ---------------------------------------------------------------------------
def structure_complaint(text: str, voice_transcript: str = '', user=None, case=None) -> dict:
    provider = get_ai_provider()
    system = GUARDRAIL_PREAMBLE + """

Task: Convert the customer's complaint into a structured case record.
Output strict JSON:
{
  "title": "short title",
  "description": "complete complaint description in customer's words",
  "suggested_category_slug": "one of: labour-recovery, bank-lien-freeze, banking-disputes, consumer-claims, insurance-claims, loan-disputes, pension-benefits, property-claims, cybercrime-fraud, other-claims",
  "claimed_amount_estimate": "numeric or null",
  "institution": "employer / bank / company name",
  "key_facts": ["fact1", "fact2"],
  "missing_info_questions": ["question1", "question2"]
}
"""
    user_prompt = f"Customer complaint:\n{text}\n\nVoice transcript (if any):\n{voice_transcript}"
    resp = provider.chat(system=system, user=user_prompt, temperature=0.1, json_mode=True)
    _log_request(feature='complaint_assistant', provider=provider, user=user, case=case,
                 prompt=user_prompt, response=resp)
    if not resp.success:
        return {'success': False, 'error': resp.error, 'needs_human_review': True}
    try:
        return {'success': True, 'data': json.loads(resp.text), 'needs_human_review': True}
    except json.JSONDecodeError:
        return {'success': False, 'error': 'Non-JSON response', 'raw': resp.text,
                'needs_human_review': True}


# ---------------------------------------------------------------------------
# AI Case Classifier
# ---------------------------------------------------------------------------
def classify_case(description: str, user=None) -> ClassificationResult:
    provider = get_ai_provider()
    system = GUARDRAIL_PREAMBLE + """

Task: Classify this complaint into one of the 10 service divisions.
Output strict JSON:
{
  "category_slug": "...",
  "subcategory_code": "e.g. LAB-01",
  "confidence": 0.0-1.0,
  "reasoning": "1-2 sentences",
  "needs_human_review": true/false
}
"""
    resp = provider.chat(system=system, user=description, temperature=0.1, json_mode=True)
    _log_request(feature='case_classifier', provider=provider, user=user,
                 prompt=description, response=resp)
    if not resp.success:
        return ClassificationResult(category='', subcategory='', confidence=0,
                                     reasoning=resp.error, needs_human_review=True)
    try:
        data = json.loads(resp.text)
        return ClassificationResult(
            category=data.get('category_slug', ''),
            subcategory=data.get('subcategory_code', ''),
            confidence=float(data.get('confidence', 0)),
            reasoning=data.get('reasoning', ''),
            needs_human_review=bool(data.get('needs_human_review', True)),
        )
    except Exception as e:
        return ClassificationResult(category='', subcategory='', confidence=0,
                                     reasoning=f'parse error: {e}', needs_human_review=True)


# ---------------------------------------------------------------------------
# AI Eligibility Assistant
# ---------------------------------------------------------------------------
def check_eligibility(case_description: str, provided_documents: list,
                       required_documents: list, user=None) -> EligibilityResult:
    provider = get_ai_provider()
    system = GUARDRAIL_PREAMBLE + """

Task: Identify missing documents and eligibility concerns.
Output JSON:
{
  "eligible": true/false,
  "missing_documents": [...],
  "missing_information": [...],
  "concerns": ["..."],
  "confidence": 0.0-1.0,
  "needs_human_review": true/false
}
"""
    user_prompt = f"""Case description: {case_description}
Provided documents: {provided_documents}
Required documents: {required_documents}
"""
    resp = provider.chat(system=system, user=user_prompt, temperature=0.1, json_mode=True)
    _log_request(feature='eligibility_assistant', provider=provider, user=user,
                 prompt=user_prompt, response=resp)
    if not resp.success:
        return EligibilityResult(eligible=False, missing_documents=required_documents,
                                  missing_information=[], concerns=[resp.error],
                                  confidence=0, needs_human_review=True)
    try:
        data = json.loads(resp.text)
        return EligibilityResult(
            eligible=bool(data.get('eligible', False)),
            missing_documents=data.get('missing_documents', []),
            missing_information=data.get('missing_information', []),
            concerns=data.get('concerns', []),
            confidence=float(data.get('confidence', 0)),
            needs_human_review=bool(data.get('needs_human_review', True)),
        )
    except Exception as e:
        return EligibilityResult(eligible=False, missing_documents=required_documents,
                                  missing_information=[], concerns=[f'parse error: {e}'],
                                  confidence=0, needs_human_review=True)


# ---------------------------------------------------------------------------
# AI Draft Assistant — prepares draft representations
# ---------------------------------------------------------------------------
def draft_representation(case_description: str, recipient: str,
                          representation_type: str, jurisdiction: str = 'india',
                          user=None) -> dict:
    provider = get_ai_provider()
    system = GUARDRAIL_PREAMBLE + f"""

Task: Draft a {representation_type} representation addressed to {recipient}.
Jurisdiction: {jurisdiction}.
Output JSON: {{"subject": "...", "body": "...", "references_to_verify": ["..."]}}
Important: cite NO laws you cannot verify. Use placeholder text like [VERIFY SECTION X]
where uncertain. The draft will be reviewed by a case manager and advocate.
"""
    resp = provider.chat(system=system, user=case_description, temperature=0.3, json_mode=True)
    _log_request(feature='draft_assistant', provider=provider, user=user,
                 prompt=case_description, response=resp)
    if not resp.success:
        return {'success': False, 'error': resp.error}
    try:
        return {'success': True, 'data': json.loads(resp.text),
                'needs_human_review': True, 'must_be_advocate_approved': True}
    except json.JSONDecodeError:
        return {'success': False, 'error': 'parse error', 'raw': resp.text}


# ---------------------------------------------------------------------------
# AI Case Summariser
# ---------------------------------------------------------------------------
def summarise_case(case_id: int, activities_text: str, user=None) -> dict:
    provider = get_ai_provider()
    system = GUARDRAIL_PREAMBLE + """

Task: Summarise the case history in 200 words for the case manager.
Output JSON: {{"summary": "...", "key_dates": ["..."], "open_actions": ["..."],
"risks": ["..."], "next_step_recommendation": "..."}}
"""
    resp = provider.chat(system=system, user=activities_text, temperature=0.2, json_mode=True)
    _log_request(feature='case_summariser', provider=provider, user=user,
                 prompt=activities_text, response=resp,
                 case_id=case_id)
    if not resp.success:
        return {'success': False, 'error': resp.error}
    try:
        return {'success': True, 'data': json.loads(resp.text), 'needs_human_review': True}
    except json.JSONDecodeError:
        return {'success': False, 'error': 'parse error'}


# ---------------------------------------------------------------------------
# AI Risk Detector
# ---------------------------------------------------------------------------
def assess_risk(case_description: str, documents_text: str, user=None) -> RiskAssessment:
    provider = get_ai_provider()
    system = GUARDRAIL_PREAMBLE + """

Task: Flag inconsistencies, suspicious patterns, or incomplete evidence.
Output JSON: {{"risk_score": 0-10, "flags": [...], "reasoning": "...",
"needs_human_review": true/false}}
"""
    user_prompt = f"Complaint: {case_description}\n\nDocuments:\n{documents_text}"
    resp = provider.chat(system=system, user=user_prompt, temperature=0.1, json_mode=True)
    _log_request(feature='risk_detector', provider=provider, user=user,
                 prompt=user_prompt, response=resp)
    if not resp.success:
        return RiskAssessment(risk_score=5, flags=[resp.error], reasoning='AI error',
                               needs_human_review=True)
    try:
        data = json.loads(resp.text)
        return RiskAssessment(
            risk_score=float(data.get('risk_score', 5)),
            flags=data.get('flags', []),
            reasoning=data.get('reasoning', ''),
            needs_human_review=bool(data.get('needs_human_review', True)),
        )
    except Exception as e:
        return RiskAssessment(risk_score=5, flags=[f'parse error: {e}'],
                               reasoning='', needs_human_review=True)


# ---------------------------------------------------------------------------
# AI Translation
# ---------------------------------------------------------------------------
def translate(text: str, target_lang: str = 'en', source_lang: str = 'auto',
              user=None) -> dict:
    provider = get_ai_provider()
    system = GUARDRAIL_PREAMBLE + f"""

Task: Translate the customer's text from {source_lang} to {target_lang}.
Output JSON: {{"translation": "...", "detected_source": "...", "confidence": 0.0-1.0}}
"""
    resp = provider.chat(system=system, user=text, temperature=0.2, json_mode=True)
    _log_request(feature='translation', provider=provider, user=user,
                 prompt=text, response=resp)
    if not resp.success:
        return {'success': False, 'error': resp.error}
    try:
        return {'success': True, 'data': json.loads(resp.text)}
    except json.JSONDecodeError:
        return {'success': False, 'error': 'parse error'}


# ---------------------------------------------------------------------------
# AI Knowledge Assistant (RAG)
# ---------------------------------------------------------------------------
def knowledge_search(query: str, jurisdiction: str = 'india', top_k: int = 5,
                     user=None) -> dict:
    """Retrieve relevant knowledge articles via simple keyword match.
    (For production: upgrade to vector similarity using Ollama embed.)"""
    qs = KnowledgeArticle.objects.filter(is_active=True)
    if jurisdiction:
        qs = qs.filter(jurisdiction__in=[jurisdiction, 'india'])
    from django.db.models import Q
    words = query.split()
    q = Q()
    for w in words:
        q |= Q(title__icontains=w) | Q(content__icontains=w)
    articles = list(qs.filter(q)[:top_k])
    return {
        'success': True,
        'articles': [
            {'title': a.title, 'slug': a.slug, 'category': a.category,
             'content_excerpt': a.content[:500], 'source': a.source,
             'source_verified': a.source_verified}
            for a in articles
        ],
        'disclaimer': 'AI-retrieved references. Verify against primary sources before use.',
    }


# ---------------------------------------------------------------------------
# AI Evidence Checker — dedicated feature
# ---------------------------------------------------------------------------
@dataclass
class EvidenceCheckResult:
    evidence_completeness: float  # 0.0-1.0
    missing_evidence: list
    weak_evidence: list  # present but insufficient
    conflicting_evidence: list  # contradictions flagged
    recommendations: list
    confidence: float
    needs_human_review: bool


def check_evidence(case_description: str, documents_text: str = '',
                    claim_amount: str = '', user=None, case_id=None) -> EvidenceCheckResult:
    """Dedicated evidence check — separate from eligibility."""
    provider = get_ai_provider()
    system = GUARDRAIL_PREAMBLE + """

Task: Assess the strength of evidence for this case.
Output JSON:
{
  "evidence_completeness": 0.0-1.0,
  "missing_evidence": ["..."],
  "weak_evidence": ["present but weak evidence items"],
  "conflicting_evidence": ["contradictions in evidence"],
  "recommendations": ["actionable next steps"],
  "confidence": 0.0-1.0,
  "needs_human_review": true
}
"""
    user_prompt = f"""Case description: {case_description}
Claim amount: {claim_amount}
Documents provided: {documents_text or 'None'}
"""
    resp = provider.chat(system=system, user=user_prompt, temperature=0.1, json_mode=True)
    _log_request(feature='evidence_checker', provider=provider, user=user,
                 prompt=user_prompt, response=resp, case_id=case_id)
    if not resp.success:
        return EvidenceCheckResult(evidence_completeness=0.0, missing_evidence=[resp.error],
                                    weak_evidence=[], conflicting_evidence=[],
                                    recommendations=['Manual evidence review required'],
                                    confidence=0, needs_human_review=True)
    try:
        data = json.loads(resp.text)
        return EvidenceCheckResult(
            evidence_completeness=float(data.get('evidence_completeness', 0)),
            missing_evidence=data.get('missing_evidence', []),
            weak_evidence=data.get('weak_evidence', []),
            conflicting_evidence=data.get('conflicting_evidence', []),
            recommendations=data.get('recommendations', []),
            confidence=float(data.get('confidence', 0)),
            needs_human_review=bool(data.get('needs_human_review', True)),
        )
    except Exception as e:
        return EvidenceCheckResult(evidence_completeness=0.0,
                                    missing_evidence=[f'parse error: {e}'],
                                    weak_evidence=[], conflicting_evidence=[],
                                    recommendations=['Manual review required'],
                                    confidence=0, needs_human_review=True)


# ---------------------------------------------------------------------------
# AI Timeline Builder
# ---------------------------------------------------------------------------
def build_timeline(case_id: int, activities_text: str, documents_text: str = '',
                    user=None) -> dict:
    """Build a chronology of events from case activities + documents."""
    provider = get_ai_provider()
    system = GUARDRAIL_PREAMBLE + """

Task: Build a chronological timeline of events for this case.
Output JSON:
{
  "timeline": [{"date": "...", "event": "...", "source": "activity|document|customer", "significance": "high|medium|low"}],
  "key_dates": [{"date": "...", "label": "...", "deadline_type": "statutory|procedural|external"}],
  "gaps": ["...missing dates or events that should be clarified"],
  "next_action_date": "...",
  "needs_human_review": true
}
"""
    user_prompt = f"""Case ID: {case_id}
Activities log: {activities_text}
Documents: {documents_text or 'None'}
"""
    resp = provider.chat(system=system, user=user_prompt, temperature=0.2, json_mode=True)
    _log_request(feature='timeline_builder', provider=provider, user=user,
                 prompt=user_prompt, response=resp, case_id=case_id)
    if not resp.success:
        return {'success': False, 'error': resp.error}
    try:
        return {'success': True, 'data': json.loads(resp.text), 'needs_human_review': True}
    except json.JSONDecodeError:
        return {'success': False, 'error': 'parse error'}


# ---------------------------------------------------------------------------
# AI Follow-up Assistant
# ---------------------------------------------------------------------------
def draft_follow_up(case_id: int, recipient: str, last_action: str,
                     days_since_last_action: int = 7, user=None) -> dict:
    """Draft a follow-up message based on case context."""
    provider = get_ai_provider()
    system = GUARDRAIL_PREAMBLE + f"""

Task: Draft a follow-up message to {recipient} about a case where no action has occurred
for {days_since_last_action} days. Last action: {last_action}.
Output JSON: {{"subject": "...", "body": "...", "tone": "formal|polite|firm|escalation"}}
"""
    resp = provider.chat(system=system, user=f'Case ID: {case_id}', temperature=0.3, json_mode=True)
    _log_request(feature='follow_up_assistant', provider=provider, user=user,
                 prompt=f'case {case_id} follow-up', response=resp, case_id=case_id)
    if not resp.success:
        return {'success': False, 'error': resp.error}
    try:
        return {'success': True, 'data': json.loads(resp.text), 'needs_human_review': True}
    except json.JSONDecodeError:
        return {'success': False, 'error': 'parse error'}


# ---------------------------------------------------------------------------
# AI Resolution Assistant
# ---------------------------------------------------------------------------
def suggest_next_steps(case_id: int, current_status: str, case_description: str,
                        previous_actions_text: str, user=None) -> dict:
    """Suggest possible next procedural steps for a case."""
    provider = get_ai_provider()
    system = GUARDRAIL_PREAMBLE + """

Task: Suggest next procedural steps for this case given current status and previous actions.
Output JSON:
{
  "suggested_steps": [
    {"step": "...", "rationale": "...", "estimated_days": int,
     "responsible_role": "case_manager|investigation_officer|advocate|documentation_officer",
     "legal_basis": "..."}
  ],
  "risks_to_consider": ["..."],
  "alternative_routes": ["..."],
  "needs_human_review": true,
  "must_be_advocate_approved": true
}
"""
    user_prompt = f"""Case ID: {case_id}
Current status: {current_status}
Description: {case_description}
Previous actions: {previous_actions_text}
"""
    resp = provider.chat(system=system, user=user_prompt, temperature=0.3, json_mode=True)
    _log_request(feature='resolution_assistant', provider=provider, user=user,
                 prompt=user_prompt, response=resp, case_id=case_id)
    if not resp.success:
        return {'success': False, 'error': resp.error}
    try:
        return {'success': True, 'data': json.loads(resp.text),
                'needs_human_review': True, 'must_be_advocate_approved': True}
    except json.JSONDecodeError:
        return {'success': False, 'error': 'parse error'}


# ---------------------------------------------------------------------------
# AI Duplicate Case Detection
# ---------------------------------------------------------------------------
def detect_duplicate_case(customer_id: int, new_case_description: str,
                            new_case_category: str, user=None) -> dict:
    """Check if customer has already filed a similar case. Returns matches + confidence."""
    from apps.cases.models import Case, CaseStatus
    from apps.customers.models import Customer
    try:
        customer = Customer.objects.get(id=customer_id)
    except Customer.DoesNotExist:
        return {'success': False, 'error': 'Customer not found'}

    # Get customer's existing open cases
    existing = Case.objects.filter(
        customer=customer,
        status__in=[CaseStatus.NEW_ENQUIRY, CaseStatus.CUSTOMER_VERIFICATION,
                    CaseStatus.CASE_INVESTIGATION, CaseStatus.ELIGIBILITY_ASSESSMENT,
                    CaseStatus.SERVICE_AGREEMENT, CaseStatus.DOCUMENTS_COLLECTED,
                    CaseStatus.CASE_PREPARATION, CaseStatus.COMPLAINT_SUBMITTED,
                    CaseStatus.AUTHORITY_RESPONSE_PENDING, CaseStatus.FOLLOW_UP],
    ).values_list('case_id', 'title', 'description', 'service_category__slug')

    if not existing:
        return {'success': True, 'duplicates': [], 'message': 'No existing open cases for this customer.'}

    # Use AI to assess similarity
    provider = get_ai_provider()
    system = GUARDRAIL_PREAMBLE + """

Task: Compare new case description against existing cases. Flag potential duplicates.
Output JSON:
{
  "duplicates": [{"case_id": "...", "similarity_score": 0.0-1.0, "reason": "..."}],
  "needs_human_review": true
}
A duplicate = same customer, same subject matter, same institution, unresolved.
"""
    existing_text = '\n'.join([f'Case {c[0]} [{c[3]}]: {c[1]} — {c[2][:200]}' for c in existing])
    user_prompt = f"""New case [{new_case_category}]: {new_case_description}

Existing open cases:
{existing_text}
"""
    resp = provider.chat(system=system, user=user_prompt, temperature=0.1, json_mode=True)
    _log_request(feature='duplicate_detection', provider=provider, user=user,
                 prompt=user_prompt, response=resp)
    if not resp.success:
        return {'success': False, 'error': resp.error}
    try:
        return {'success': True, 'data': json.loads(resp.text), 'needs_human_review': True}
    except json.JSONDecodeError:
        return {'success': False, 'error': 'parse error'}


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
def _log_request(*, feature: str, provider, user, prompt: str,
                 response: AIResponse, case=None, case_id=None):
    try:
        from apps.cases.models import Case
        case_obj = None
        if case_id:
            case_obj = Case.objects.filter(id=case_id).first()
        elif case:
            case_obj = case
        from apps.tenants.middleware import get_current_tenant
        tenant = get_current_tenant()
        AIRequestLog.objects.create(
            tenant=tenant, user=user, case=case_obj,
            feature=feature, provider=provider.name,
            model=getattr(provider, 'model', ''),
            prompt=prompt[:8000],
            response=response.text[:8000],
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            success=response.success,
            error=response.error,
        )
    except Exception as e:
        log.warning(f'Failed to log AI request: {e}')
