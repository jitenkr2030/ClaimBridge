from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import (
    AIRequestLogViewSet, KnowledgeArticleViewSet,
    ComplaintStructureView, CaseClassifyView, EligibilityCheckView,
    DraftRepresentationView, CaseSummariseView, RiskAssessView,
    TranslateView, KnowledgeSearchView,
    EvidenceCheckView, TimelineBuildView, FollowUpDraftView,
    ResolutionSuggestView, DuplicateDetectView,
)

app_name = 'ai_api'

router = DefaultRouter()
router.register('ai/logs', AIRequestLogViewSet, basename='ai-log')
router.register('ai/knowledge', KnowledgeArticleViewSet, basename='ai-knowledge')

urlpatterns = [
    path('', include(router.urls)),
    path('ai/complaint/structure', ComplaintStructureView.as_view(), name='ai-complaint-structure'),
    path('ai/case/classify', CaseClassifyView.as_view(), name='ai-case-classify'),
    path('ai/eligibility/check', EligibilityCheckView.as_view(), name='ai-eligibility-check'),
    path('ai/draft/representation', DraftRepresentationView.as_view(), name='ai-draft-rep'),
    path('ai/case/summarise', CaseSummariseView.as_view(), name='ai-case-summarise'),
    path('ai/risk/assess', RiskAssessView.as_view(), name='ai-risk-assess'),
    path('ai/translate', TranslateView.as_view(), name='ai-translate'),
    path('ai/knowledge/search', KnowledgeSearchView.as_view(), name='ai-knowledge-search'),
    # New AI endpoints
    path('ai/evidence/check', EvidenceCheckView.as_view(), name='ai-evidence-check'),
    path('ai/timeline/build', TimelineBuildView.as_view(), name='ai-timeline-build'),
    path('ai/follow-up/draft', FollowUpDraftView.as_view(), name='ai-follow-up'),
    path('ai/resolution/suggest', ResolutionSuggestView.as_view(), name='ai-resolution'),
    path('ai/duplicate/detect', DuplicateDetectView.as_view(), name='ai-duplicate'),
]
