from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import ChatThreadViewSet, ChatMessageViewSet

app_name = 'chat_api'

router = DefaultRouter()
router.register('chat/threads', ChatThreadViewSet, basename='chat-thread')
router.register('chat/messages', ChatMessageViewSet, basename='chat-message')

urlpatterns = [path('', include(router.urls))]
