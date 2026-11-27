from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import RecoveryTransactionViewSet, SettlementViewSet

app_name = 'recovery_api'

router = DefaultRouter()
router.register('recovery/transactions', RecoveryTransactionViewSet, basename='recovery-txn')
router.register('recovery/settlements', SettlementViewSet, basename='settlement')

urlpatterns = [path('', include(router.urls))]
