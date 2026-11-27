from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import CybercrimeCaseDetailViewSet

app_name = 'cybercrime_api'
router = DefaultRouter()
router.register('cybercrime/case-details', CybercrimeCaseDetailViewSet, basename='cybercrime-detail')
urlpatterns = [path('', include(router.urls))]
