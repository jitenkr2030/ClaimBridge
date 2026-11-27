from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import WorkflowViewSet

app_name = 'workflows_api'

router = DefaultRouter()
router.register('workflows', WorkflowViewSet, basename='workflow')

urlpatterns = [path('', include(router.urls))]
