from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import (
    AgreementTemplateViewSet, ServiceAgreementViewSet, DigitalConsentViewSet,
)

app_name = 'agreements_api'

router = DefaultRouter()
router.register('agreements/templates', AgreementTemplateViewSet, basename='agreement-template')
router.register('agreements', ServiceAgreementViewSet, basename='agreement')
router.register('agreements/consents', DigitalConsentViewSet, basename='consent')

urlpatterns = [path('', include(router.urls))]
