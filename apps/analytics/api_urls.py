from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import DashboardSnapshotViewSet, live_dashboard

app_name = 'analytics_api'

router = DefaultRouter()
router.register('analytics/snapshots', DashboardSnapshotViewSet, basename='analytics-snapshot')

urlpatterns = [
    path('', include(router.urls)),
    path('analytics/dashboard', live_dashboard, name='live-dashboard'),
]
