"""
Notification dispatcher — multi-provider abstraction.

Routes by channel to the right provider adapter:
  SMS      -> MSG91 (primary), Twilio (fallback)
  WHATSAPP -> Gupshup
  EMAIL    -> SES (primary), Django SMTP (fallback in DEBUG)

All adapters implement send(notification) -> (success: bool, message_id: str, response: dict)
"""
import logging
from datetime import timedelta
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from celery import shared_task
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from .models import Notification, NotificationTemplate, NotificationStatus, NotificationPayload, NotificationChannel

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Provider adapters
# ---------------------------------------------------------------------------

class Msg91Adapter:
    """MSG91 SMS / OTP."""
    name = 'msg91'

    @classmethod
    def send(cls, notification: Notification) -> tuple[bool, str, dict]:
        try:
            import requests
        except ImportError:
            return False, '', {'error': 'requests not installed'}
        cfg = settings.MSG91
        if not cfg['AUTH_KEY']:
            log.warning('MSG91 not configured — skipping SMS send (debug mode).')
            return True, f'debug-{notification.id}', {'debug': True, 'to': notification.to}
        url = f"{cfg['BASE_URL']}/sms"
        payload = {
            'sender': cfg['SENDER_ID'],
            'message': notification.body,
            'short_url': '0',
            'mobiles': notification.to.lstrip('+'),
            'authkey': cfg['AUTH_KEY'],
        }
        try:
            r = requests.post(url, data=payload, timeout=15)
            data = r.json() if r.headers.get('content-type', '').startswith('application/json') else {'raw': r.text}
            if r.status_code == 200 and data.get('type') != 'error':
                return True, data.get('message', ''), data
            return False, '', data
        except Exception as e:
            return False, '', {'error': str(e)}


class TwilioAdapter:
    name = 'twilio'

    @classmethod
    def send(cls, notification: Notification) -> tuple[bool, str, dict]:
        try:
            from twilio.rest import Client
        except ImportError:
            return False, '', {'error': 'twilio not installed'}
        cfg = settings.TWILIO_CONFIG
        if not cfg['ACCOUNT_SID']:
            return False, '', {'error': 'Twilio not configured'}
        client = Client(cfg['ACCOUNT_SID'], cfg['AUTH_TOKEN'])
        try:
            msg = client.messages.create(
                body=notification.body,
                from_=cfg['FROM_NUMBER'],
                to=notification.to,
            )
            return True, msg.sid, {'sid': msg.sid}
        except Exception as e:
            return False, '', {'error': str(e)}


class GupshupAdapter:
    """WhatsApp Business API via Gupshup."""
    name = 'gupshup'

    @classmethod
    def send(cls, notification: Notification) -> tuple[bool, str, dict]:
        try:
            import requests
        except ImportError:
            return False, '', {'error': 'requests not installed'}
        cfg = settings.GUPSHUP
        if not cfg['API_KEY']:
            log.warning('Gupshup not configured — skipping WhatsApp send.')
            return True, f'debug-{notification.id}', {'debug': True, 'to': notification.to}
        url = f"{cfg['BASE_URL']}/template/msg"
        payload = {
            'channel': 'whatsapp',
            'source': '919999999999',  # ClaimBridge WhatsApp number
            'destination': notification.to.lstrip('+'),
            'template': notification.template_id,
            'variables': notification.context,
        }
        headers = {'apikey': cfg['API_KEY'], 'Content-Type': 'application/x-www-form-urlencoded'}
        try:
            r = requests.post(url, data=payload, headers=headers, timeout=15)
            data = r.json() if r.headers.get('content-type', '').startswith('application/json') else {'raw': r.text}
            if r.status_code == 202 and data.get('status') == 'submitted':
                return True, data.get('messageId', ''), data
            return False, '', data
        except Exception as e:
            return False, '', {'error': str(e)}


class SesAdapter:
    """Amazon SES transactional email."""
    name = 'ses'

    @classmethod
    def send(cls, notification: Notification) -> tuple[bool, str, dict]:
        cfg = settings.SES_CONFIG
        if not cfg['ACCESS_KEY_ID']:
            # Fallback to Django SMTP (debug/dev)
            sent = send_mail(
                subject=notification.subject or 'ClaimBridge Notification',
                message=notification.body,
                from_email=cfg['FROM_ADDRESS'],
                recipient_list=[notification.to],
                fail_silently=True,
            )
            return bool(sent), f'smtp-{notification.id}', {'sent': sent}
        try:
            import boto3
            client = boto3.client(
                'ses',
                aws_access_key_id=cfg['ACCESS_KEY_ID'],
                aws_secret_access_key=cfg['SECRET_ACCESS_KEY'],
                region_name=cfg['REGION_NAME'],
            )
            r = client.send_email(
                Source=cfg['FROM_ADDRESS'],
                Destination={'ToAddresses': [notification.to]},
                Message={
                    'Subject': {'Data': notification.subject or 'ClaimBridge Notification'},
                    'Body': {'Text': {'Data': notification.body}, 'Html': {'Data': f'<pre>{notification.body}</pre>'}},
                },
            )
            return True, r['MessageId'], {'message_id': r['MessageId']}
        except Exception as e:
            return False, '', {'error': str(e)}


CHANNEL_PROVIDERS = {
    NotificationChannel.SMS: [Msg91Adapter, TwilioAdapter],
    NotificationChannel.WHATSAPP: [GupshupAdapter],
    NotificationChannel.EMAIL: [SesAdapter],
    NotificationChannel.PUSH: [],  # FCM — wire when mobile tokens exist
    NotificationChannel.IN_APP: [],  # Stored on Customer/User notification centre
}


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

class NotificationDispatcher:
    """Static dispatcher API."""

    @staticmethod
    def dispatch_async(channel: str, payload: NotificationPayload) -> Notification:
        """Create notification record + queue Celery task."""
        # Resolve template
        try:
            tpl = NotificationTemplate.objects.get(code=payload.template_id, channel=channel, active=True)
            rendered = tpl.render(payload.context)
        except NotificationTemplate.DoesNotExist:
            rendered = {'subject': payload.subject, 'body': payload.body or ''}

        from apps.tenants.models import Tenant
        tenant = Tenant.objects.filter(id=payload.tenant_id).first() if payload.tenant_id else None
        notification = Notification.objects.create(
            tenant=tenant,
            channel=channel,
            to=payload.to,
            template_id=payload.template_id,
            subject=rendered['subject'],
            body=rendered['body'],
            context=payload.context,
            status=NotificationStatus.QUEUED,
        )
        _send_notification.delay(notification.id)
        return notification

    @staticmethod
    def send_now(notification_id: int) -> bool:
        """Actual send — called by Celery task."""
        try:
            notification = Notification.objects.select_related('tenant').get(id=notification_id)
        except Notification.DoesNotExist:
            return False

        providers = CHANNEL_PROVIDERS.get(notification.channel, [])
        if not providers:
            notification.status = NotificationStatus.FAILED
            notification.error = 'No provider configured for channel'
            notification.save()
            return False

        last_error = ''
        for provider_cls in providers:
            notification.attempts += 1
            notification.last_attempt_at = timezone.now()
            success, message_id, response = provider_cls.send(notification)
            notification.provider = provider_cls.name
            notification.provider_message_id = message_id
            notification.provider_response = response
            if success:
                notification.status = NotificationStatus.SENT
                notification.sent_at = timezone.now()
                notification.save()
                return True
            last_error = response.get('error', 'Unknown error')
            notification.error = last_error

        # All providers failed — schedule retry
        if notification.attempts < 3:
            notification.status = NotificationStatus.RETRY
            notification.next_retry_at = timezone.now() + timedelta(minutes=2 ** notification.attempts)
        else:
            notification.status = NotificationStatus.FAILED
        notification.save()
        return False


@shared_task(bind=True, max_retries=3, default_retry_delay=120)
def _send_notification(self, notification_id: int):
    ok = NotificationDispatcher.send_now(notification_id)
    if not ok:
        from apps.notifications.models import Notification, NotificationStatus
        try:
            n = Notification.objects.get(id=notification_id)
            if n.status == NotificationStatus.RETRY and n.attempts < 3:
                raise self.retry(countdown=2 ** n.attempts)
        except Notification.DoesNotExist:
            pass
