from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import PartnerViewSet, PartnerReferralViewSet

app_name = 'partners_api'

router = DefaultRouter()
router.register('partners', PartnerViewSet, basename='partner')
router.register('partners/referrals', PartnerReferralViewSet, basename='partner-referral')

urlpatterns = [path('', include(router.urls))]
