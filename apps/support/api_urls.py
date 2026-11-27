from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import (
    CallbackRequestViewSet, SupportTicketViewSet, FaqArticleViewSet,
)

app_name = 'support_api'

router = DefaultRouter()
router.register('support/callbacks', CallbackRequestViewSet, basename='callback')
router.register('support/tickets', SupportTicketViewSet, basename='support-ticket')
router.register('support/faqs', FaqArticleViewSet, basename='faq')

urlpatterns = [path('', include(router.urls))]
