from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PaymentViewSet, cashfree_webhook

app_name = 'payments_api'

router = DefaultRouter()
router.register('payments', PaymentViewSet, basename='payment')

urlpatterns = [
    path('', include(router.urls)),
    path('payments/webhook/', cashfree_webhook, name='cashfree-webhook'),
]
