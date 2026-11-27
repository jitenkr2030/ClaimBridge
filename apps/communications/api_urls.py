from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import CommunicationTemplateViewSet, DraftCorrespondenceViewSet

app_name = 'communications_api'

router = DefaultRouter()
router.register('communications/templates', CommunicationTemplateViewSet, basename='comm-template')
router.register('communications/drafts', DraftCorrespondenceViewSet, basename='comm-draft')

urlpatterns = [path('', include(router.urls))]
