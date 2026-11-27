from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import GovernmentAuthorityViewSet, AuthoritySubmissionViewSet

app_name = 'integrations_api'

router = DefaultRouter()
router.register('integrations/authorities', GovernmentAuthorityViewSet, basename='authority')
router.register('integrations/submissions', AuthoritySubmissionViewSet, basename='authority-submission')

urlpatterns = [path('', include(router.urls))]
