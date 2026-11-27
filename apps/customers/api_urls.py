"""Customer API URLs."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import (
    CustomerViewSet, CustomerConsentViewSet, CustomerBankAccountViewSet,
    CustomerFeedbackViewSet, CaseManagerRatingViewSet,
)

app_name = 'customers_api'

router = DefaultRouter()
router.register('customers', CustomerViewSet, basename='customer')
router.register('customers/consents', CustomerConsentViewSet, basename='customer-consent')
router.register('customers/bank-accounts', CustomerBankAccountViewSet, basename='customer-bank')
router.register('customers/feedback', CustomerFeedbackViewSet, basename='customer-feedback')
router.register('customers/ratings', CaseManagerRatingViewSet, basename='manager-rating')

urlpatterns = [
    path('', include(router.urls)),
]
