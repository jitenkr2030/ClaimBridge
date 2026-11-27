from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import BankingDisputeDetailViewSet

app_name = 'banking_disputes_api'
router = DefaultRouter()
router.register('banking/case-details', BankingDisputeDetailViewSet, basename='banking-dispute')
urlpatterns = [path('', include(router.urls))]
