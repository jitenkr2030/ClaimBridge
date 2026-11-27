from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import InsuranceClaimDetailViewSet

app_name = 'insurance_claims_api'
router = DefaultRouter()
router.register('insurance/case-details', InsuranceClaimDetailViewSet, basename='insurance-detail')
urlpatterns = [path('', include(router.urls))]
