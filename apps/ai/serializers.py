"""AI Assistant API."""
from rest_framework import serializers, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from dataclasses import asdict
from apps.accounts.permissions import IsStaff, IsOwnerOrStaff
from .models import AIRequestLog, KnowledgeArticle
from . import services


class AIRequestLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIRequestLog
        fields = '__all__'


class AIRequestLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AIRequestLogSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = AIRequestLog.objects.all()
    filterset_fields = ['feature', 'success', 'human_reviewed']


class ComplaintStructureView(APIView):
    """POST /api/ai/complaint/structure {text, voice_transcript?}"""
    permission_classes = [IsAuthenticated]
    def post(self, request):
        text = request.data.get('text', '')
        voice = request.data.get('voice_transcript', '')
        result = services.structure_complaint(text=text, voice_transcript=voice,
                                              user=request.user)
        return Response(result)


class CaseClassifyView(APIView):
    """POST /api/ai/case/classify {description}"""
    permission_classes = [IsAuthenticated]
    def post(self, request):
        result = services.classify_case(request.data.get('description', ''), user=request.user)
        return Response(asdict(result))


class EligibilityCheckView(APIView):
    """POST /api/ai/eligibility/check {case_description, provided_documents, required_documents}"""
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        result = services.check_eligibility(
            case_description=request.data.get('case_description', ''),
            provided_documents=request.data.get('provided_documents', []),
            required_documents=request.data.get('required_documents', []),
            user=request.user,
        )
        return Response(asdict(result))


class DraftRepresentationView(APIView):
    """POST /api/ai/draft/representation {case_description, recipient, representation_type}"""
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        result = services.draft_representation(
            case_description=request.data.get('case_description', ''),
            recipient=request.data.get('recipient', ''),
            representation_type=request.data.get('representation_type', 'grievance'),
            jurisdiction=request.data.get('jurisdiction', 'india'),
            user=request.user,
        )
        return Response(result)


class CaseSummariseView(APIView):
    """POST /api/ai/case/summarise {case_id, activities_text}"""
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        result = services.summarise_case(
            case_id=request.data.get('case_id'),
            activities_text=request.data.get('activities_text', ''),
            user=request.user,
        )
        return Response(result)


class RiskAssessView(APIView):
    """POST /api/ai/risk/assess {case_description, documents_text}"""
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        result = services.assess_risk(
            case_description=request.data.get('case_description', ''),
            documents_text=request.data.get('documents_text', ''),
            user=request.user,
        )
        return Response(asdict(result))


class TranslateView(APIView):
    """POST /api/ai/translate {text, target_lang, source_lang?}"""
    permission_classes = [IsAuthenticated]
    def post(self, request):
        result = services.translate(
            text=request.data.get('text', ''),
            target_lang=request.data.get('target_lang', 'en'),
            source_lang=request.data.get('source_lang', 'auto'),
            user=request.user,
        )
        return Response(result)


class KnowledgeSearchView(APIView):
    """POST /api/ai/knowledge/search {query, jurisdiction?}"""
    permission_classes = [IsAuthenticated]
    def post(self, request):
        result = services.knowledge_search(
            query=request.data.get('query', ''),
            jurisdiction=request.data.get('jurisdiction', 'india'),
            user=request.user,
        )
        return Response(result)


# --- NEW AI endpoints ---

class EvidenceCheckView(APIView):
    """POST /api/ai/evidence/check {case_description, documents_text, claim_amount}"""
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        result = services.check_evidence(
            case_description=request.data.get('case_description', ''),
            documents_text=request.data.get('documents_text', ''),
            claim_amount=str(request.data.get('claim_amount', '')),
            user=request.user,
            case_id=request.data.get('case_id'),
        )
        return Response(asdict(result))


class TimelineBuildView(APIView):
    """POST /api/ai/timeline/build {case_id, activities_text, documents_text}"""
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        result = services.build_timeline(
            case_id=request.data.get('case_id'),
            activities_text=request.data.get('activities_text', ''),
            documents_text=request.data.get('documents_text', ''),
            user=request.user,
        )
        return Response(result)


class FollowUpDraftView(APIView):
    """POST /api/ai/follow-up/draft {case_id, recipient, last_action, days_since_last_action}"""
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        result = services.draft_follow_up(
            case_id=request.data.get('case_id'),
            recipient=request.data.get('recipient', ''),
            last_action=request.data.get('last_action', ''),
            days_since_last_action=request.data.get('days_since_last_action', 7),
            user=request.user,
        )
        return Response(result)


class ResolutionSuggestView(APIView):
    """POST /api/ai/resolution/suggest {case_id, current_status, case_description, previous_actions_text}"""
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        result = services.suggest_next_steps(
            case_id=request.data.get('case_id'),
            current_status=request.data.get('current_status', ''),
            case_description=request.data.get('case_description', ''),
            previous_actions_text=request.data.get('previous_actions_text', ''),
            user=request.user,
        )
        return Response(result)


class DuplicateDetectView(APIView):
    """POST /api/ai/duplicate/detect {customer_id, new_case_description, new_case_category}"""
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        result = services.detect_duplicate_case(
            customer_id=request.data.get('customer_id'),
            new_case_description=request.data.get('new_case_description', ''),
            new_case_category=request.data.get('new_case_category', ''),
            user=request.user,
        )
        return Response(result)


class KnowledgeArticleSerializer(serializers.ModelSerializer):
    class Meta:
        model = KnowledgeArticle
        fields = '__all__'


class KnowledgeArticleViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = KnowledgeArticleSerializer
    permission_classes = [IsAuthenticated]
    queryset = KnowledgeArticle.objects.filter(is_active=True)
    filterset_fields = ['category', 'jurisdiction']
    search_fields = ['title', 'content']
