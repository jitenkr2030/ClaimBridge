from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import ConsumerClaimDetailViewSet

app_name = 'consumer_claims_api'
router = DefaultRouter()
router.register('consumer/case-details', ConsumerClaimDetailViewSet, basename='consumer-detail')
urlpatterns = [path('', include(router.urls))]
