"""Service API URLs."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import (
    ServiceCategoryViewSet, ServiceSubcategoryViewSet, ServicePackageViewSet,
)

app_name = 'services_api'

router = DefaultRouter()
router.register('services/categories', ServiceCategoryViewSet, basename='service-category')
router.register('services/subcategories', ServiceSubcategoryViewSet, basename='service-subcategory')
router.register('services/packages', ServicePackageViewSet, basename='service-package')

urlpatterns = [
    path('', include(router.urls)),
]
