from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import LoanDisputeDetailViewSet

app_name = 'loan_disputes_api'
router = DefaultRouter()
router.register('loan/case-details', LoanDisputeDetailViewSet, basename='loan-detail')
urlpatterns = [path('', include(router.urls))]
