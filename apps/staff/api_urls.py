"""Staff API URLs."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import BranchViewSet, EmployeeViewSet

app_name = 'staff_api'

router = DefaultRouter()
router.register('staff/branches', BranchViewSet, basename='branch')
router.register('staff/employees', EmployeeViewSet, basename='employee')

urlpatterns = [
    path('', include(router.urls)),
]
