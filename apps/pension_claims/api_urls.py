from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import PensionClaimDetailViewSet

app_name = 'pension_claims_api'
router = DefaultRouter()
router.register('pension/case-details', PensionClaimDetailViewSet, basename='pension-detail')
urlpatterns = [path('', include(router.urls))]
