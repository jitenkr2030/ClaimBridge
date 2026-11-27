from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import PropertyClaimDetailViewSet

app_name = 'property_claims_api'
router = DefaultRouter()
router.register('property/case-details', PropertyClaimDetailViewSet, basename='property-detail')
urlpatterns = [path('', include(router.urls))]
