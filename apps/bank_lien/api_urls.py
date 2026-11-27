from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import (
    BankLienCaseDetailViewSet, LienTransactionViewSet, IssuingAuthorityViewSet,
)

app_name = 'bank_lien_api'

router = DefaultRouter()
router.register('bank-lien/cases', BankLienCaseDetailViewSet, basename='bank-lien-case')
router.register('bank-lien/transactions', LienTransactionViewSet, basename='bank-lien-txn')
router.register('bank-lien/authorities', IssuingAuthorityViewSet, basename='bank-lien-authority')

urlpatterns = [path('', include(router.urls))]
