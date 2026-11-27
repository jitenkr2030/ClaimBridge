"""Cases API URLs."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import (
    CaseViewSet, CaseActivityViewSet, CaseTaskViewSet, CaseCommunicationViewSet,
    CaseIntakeChecklistViewSet, CaseCommentViewSet, CaseTransferViewSet,
    CaseClosureReportViewSet,
)

app_name = 'cases_api'

router = DefaultRouter()
router.register('cases', CaseViewSet, basename='case')
router.register('cases/activities', CaseActivityViewSet, basename='case-activity')
router.register('cases/tasks', CaseTaskViewSet, basename='case-task')
router.register('cases/communications', CaseCommunicationViewSet, basename='case-comm')
router.register('cases/intake-checklists', CaseIntakeChecklistViewSet, basename='case-intake')
router.register('cases/comments', CaseCommentViewSet, basename='case-comment')
router.register('cases/transfers', CaseTransferViewSet, basename='case-transfer')
router.register('cases/closure-reports', CaseClosureReportViewSet, basename='case-closure')

urlpatterns = [path('', include(router.urls))]
