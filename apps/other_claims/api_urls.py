from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import OtherClaimDetailViewSet

app_name = 'other_claims_api'
router = DefaultRouter()
router.register('other/case-details', OtherClaimDetailViewSet, basename='other-detail')
urlpatterns = [path('', include(router.urls))]
