from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import DocumentViewSet, DocumentTypeViewSet

app_name = 'documents_api'

router = DefaultRouter()
router.register('documents', DocumentViewSet, basename='document')
router.register('documents/types', DocumentTypeViewSet, basename='document-type')

urlpatterns = [path('', include(router.urls))]
