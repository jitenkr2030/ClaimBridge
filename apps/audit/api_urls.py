from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import (
    AuditActionViewSet, DataSubjectRequestViewSet, DataBreachReportViewSet,
)

app_name = 'audit_api'

router = DefaultRouter()
router.register('audit/actions', AuditActionViewSet, basename='audit-action')
router.register('audit/data-requests', DataSubjectRequestViewSet, basename='data-request')
router.register('audit/breaches', DataBreachReportViewSet, basename='breach')

urlpatterns = [path('', include(router.urls))]
