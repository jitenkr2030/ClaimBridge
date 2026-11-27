from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import NotificationViewSet, NotificationTemplateViewSet
from .webhooks import (
    gupshup_inbound_webhook, msg91_delivery_webhook, twilio_webhook,
)

app_name = 'notifications_api'

router = DefaultRouter()
router.register('notifications', NotificationViewSet, basename='notification')
router.register('notifications/templates', NotificationTemplateViewSet, basename='notification-template')

urlpatterns = [
    path('', include(router.urls)),
    # Inbound webhooks (no auth required — verified via signature)
    path('notifications/webhook/gupshup/', gupshup_inbound_webhook, name='gupshup-webhook'),
    path('notifications/webhook/msg91/', msg91_delivery_webhook, name='msg91-webhook'),
    path('notifications/webhook/twilio/', twilio_webhook, name='twilio-webhook'),
]
