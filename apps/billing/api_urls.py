from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import InvoiceViewSet

app_name = 'billing_api'

router = DefaultRouter()
router.register('billing/invoices', InvoiceViewSet, basename='invoice')

urlpatterns = [path('', include(router.urls))]
