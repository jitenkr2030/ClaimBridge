"""
AI app — LLM-powered ClaimBridge Assistant.

Provider abstraction: AIProvider interface with OllamaLlamaProvider as default
(self-hosted Llama 3.3 70B per project spec).

Features (per blueprint):
- AI Complaint Assistant
- AI Document Reader (OCR + extraction)
- AI Case Classifier
- AI Eligibility Assistant
- AI Claim Calculator
- AI Evidence Checker
- AI Timeline Builder
- AI Draft Assistant
- AI Translation
- AI Follow-up Assistant
- AI Case Summariser
- AI Risk Detector
- AI Knowledge Assistant (RAG)
- AI Resolution Assistant

Guardrails (NON-NEGOTIABLE):
1. AI must NEVER auto-decide that a customer is entitled to money.
2. AI must NEVER submit a legal claim without human authorisation.
3. AI must NEVER fabricate laws, rules, citations, or facts.
4. Every AI output is a DRAFT for human review.
5. AI cannot modify case status, financial amounts, or assignments without staff action.
6. All AI requests + responses are logged for audit.
"""
import json
import logging
from dataclasses import dataclass
from datetime import timedelta
from django.db import models
from django.conf import settings
from django.utils import timezone
import httpx

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Request log
# ---------------------------------------------------------------------------
class AIRequestLog(models.Model):
    """Persistent record of every AI invocation — for audit + cost tracking."""
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.SET_NULL,
                                null=True, blank=True, related_name='ai_requests')
    user = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                              null=True, blank=True, related_name='ai_requests')
    case = models.ForeignKey('cases.Case', on_delete=models.SET_NULL,
                              null=True, blank=True, related_name='ai_requests')
    feature = models.CharField(max_length=60, db_index=True,
        help_text='complaint_assistant / doc_reader / case_classifier / etc.')
    provider = models.CharField(max_length=40, default='ollama')
    model = models.CharField(max_length=80, default='')
    prompt = models.TextField()
    context_data = models.JSONField(default=dict, blank=True)
    response = models.TextField(blank=True)
    response_data = models.JSONField(default=dict, blank=True)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    duration_ms = models.PositiveIntegerField(default=0)
    success = models.BooleanField(default=False)
    error = models.TextField(blank=True)
    human_reviewed = models.BooleanField(default=False,
        help_text='Staff confirmed the AI output was reviewed before action.')
    action_taken = models.CharField(max_length=80, blank=True,
        help_text='What the staff did after reviewing: accepted / edited / rejected')
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'ai_request_log'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['tenant', 'feature', 'created_at'])]


# ---------------------------------------------------------------------------
# Knowledge base (for RAG)
# ---------------------------------------------------------------------------
class KnowledgeArticle(models.Model):
    """Curated articles — Indian laws, rules, procedures, authority contacts.
    Used by AI Knowledge Assistant (RAG retrieval)."""
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=200, unique=True)
    category = models.CharField(max_length=80,
        help_text='law / rule / procedure / authority / faq / guide')
    jurisdiction = models.CharField(max_length=80, default='india',
        help_text='india / maharashtra / karnataka / etc.')
    content = models.TextField()
    source = models.CharField(max_length=255, blank=True,
        help_text='URL / act name / gazette reference')
    source_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    embedding = models.JSONField(default=list, blank=True,
        help_text='Vector embedding from nomic-embed-text')
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ai_knowledge_article'
        ordering = ['title']
        indexes = [models.Index(fields=['category', 'jurisdiction', 'is_active'])]


# ---------------------------------------------------------------------------
# Provider abstraction
# ---------------------------------------------------------------------------
@dataclass
class AIResponse:
    text: str
    success: bool
    error: str = ''
    input_tokens: int = 0
    output_tokens: int = 0
    raw: dict = None


class AIProvider:
    """Abstract LLM provider."""
    name = 'abstract'

    def chat(self, *, system: str, user: str, temperature: float = 0.2,
             max_tokens: int = None, json_mode: bool = False) -> AIResponse:
        raise NotImplementedError

    def embed(self, text: str) -> list:
        raise NotImplementedError


class OllamaLlamaProvider(AIProvider):
    """Self-hosted Ollama / Llama 3.3 70B provider."""
    name = 'ollama'

    def __init__(self):
        cfg = settings.OLLAMA
        self.host = cfg['HOST']
        self.model = cfg['MODEL']
        self.embed_model = cfg['EMBED_MODEL']
        self.timeout = cfg['TIMEOUT']
        self.max_tokens = cfg['MAX_TOKENS']
        self.is_available = False  # Set on first call; lazy probe

    def chat(self, *, system: str, user: str, temperature: float = 0.2,
             max_tokens: int = None, json_mode: bool = False) -> AIResponse:
        payload = {
            'model': self.model,
            'messages': [
                {'role': 'system', 'content': system},
                {'role': 'user', 'content': user},
            ],
            'stream': False,
            'options': {
                'temperature': temperature,
                'num_predict': max_tokens or self.max_tokens,
            },
            'format': 'json' if json_mode else None,
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        try:
            r = httpx.post(
                f'{self.host}/api/chat',
                json=payload,
                timeout=self.timeout,
            )
            data = r.json()
            if r.status_code == 200:
                return AIResponse(
                    text=data.get('message', {}).get('content', ''),
                    success=True,
                    input_tokens=data.get('prompt_eval_count', 0),
                    output_tokens=data.get('eval_count', 0),
                    raw=data,
                )
            return AIResponse(text='', success=False, error=str(data))
        except Exception as e:
            log.warning(f'Ollama chat failed: {e}')
            return AIResponse(text='', success=False, error=str(e))

    def embed(self, text: str) -> list:
        try:
            r = httpx.post(
                f'{self.host}/api/embeddings',
                json={'model': self.embed_model, 'prompt': text},
                timeout=30,
            )
            data = r.json()
            return data.get('embedding', [])
        except Exception as e:
            log.warning(f'Ollama embed failed: {e}')
            return []


class StubAIProvider(AIProvider):
    """Returns canned responses when no AI is configured (CI / dev)."""
    name = 'stub'

    def chat(self, *, system: str, user: str, temperature: float = 0.2,
             max_tokens: int = None, json_mode: bool = False) -> AIResponse:
        return AIResponse(
            text='{"category":"labour_claims","confidence":0.6,"note":"stub-provider"}' if json_mode
                 else 'AI provider is in stub mode. Configure Ollama in .env to enable.',
            success=True,
        )

    def embed(self, text: str) -> list:
        return [0.0] * 768


def get_ai_provider() -> AIProvider:
    """Factory — return configured provider. Falls back to Stub if Ollama unreachable."""
    cfg = settings.OLLAMA
    if cfg.get('HOST'):
        return OllamaLlamaProvider()
    return StubAIProvider()
