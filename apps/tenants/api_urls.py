"""Tenant API URLs."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import TenantViewSet

app_name = 'tenants_api'

router = DefaultRouter()
router.register('tenants', TenantViewSet, basename='tenant')

urlpatterns = [
    path('', include(router.urls)),
]
