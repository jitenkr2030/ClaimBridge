"""
Inbound webhook receivers for SMS/WhatsApp delivery reports + incoming messages.

Endpoints (registered in api_urls.py):
- /api/notifications/webhook/gupshup/  — inbound WhatsApp messages
- /api/notifications/webhook/msg91/    — delivery reports
- /api/notifications/webhook/twilio/   — inbound SMS + delivery reports
"""
import json
import logging
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny

log = logging.getLogger(__name__)


@csrf_exempt
@require_POST
def gupshup_inbound_webhook(request):
    """Gupshup inbound WhatsApp message webhook.

    Gupshup sends a JSON payload with 'message' object containing:
    - type: text / image / document / etc.
    - text / caption: actual message content
    - sender: phone number
    - timestamp

    We:
    1. Parse the message
    2. Find the customer by phone
    3. Find their active case(s)
    4. Create a ChatMessage in the case's chat thread
    5. Auto-acknowledge (handled by Gupshup template reply)
    """
    try:
        payload = json.loads(request.body.decode())
    except json.JSONDecodeError:
        return HttpResponse('Bad JSON', status=400)

    # Gupshup payload structure
    message = payload.get('message', {})
    sender = payload.get('sender', {}).get('phone', '') or payload.get('mobile', '')
    msg_type = message.get('type', 'text')
    msg_id = payload.get('messageId', '') or payload.get('message_id', '')

    if not sender:
        log.warning('Gupshup webhook: no sender in payload')
        return HttpResponse('OK', status=200)

    # Normalize phone
    if not sender.startswith('+'):
        sender = '+' + sender

    # Extract message body based on type
    body = ''
    if msg_type == 'text':
        body = message.get('text', '')
    elif msg_type == 'image':
        body = f'[Image received: {message.get("caption", "")}]'
    elif msg_type == 'document':
        body = f'[Document received: {message.get("caption", "")}]'
    elif msg_type == 'audio':
        body = '[Voice message received]'
    elif msg_type == 'location':
        body = f'[Location shared: {message.get("longitude")}, {message.get("latitude")}]'
    else:
        body = f'[{msg_type} received]'

    # Find customer + active case chat thread
    try:
        from apps.customers.models import Customer
        from apps.chat.models import ChatThread, ChatMessage
        from apps.accounts.models import User
        from apps.cases.models import CaseCommunication, Case

        customer = Customer.objects.filter(phone=sender).first()
        if not customer:
            log.info(f'Gupshup webhook: no customer found for {sender}')
            return HttpResponse('OK', status=200)

        # Find most recent active chat thread
        thread = (
            ChatThread.objects
            .filter(customer=customer, is_active=True)
            .order_by('-last_message_at')
            .first()
        )
        if not thread:
            log.info(f'Gupshup webhook: no active chat for customer {customer.id}')
            # Create a CaseCommunication record at least
            case = Case.objects.filter(customer=customer, status__in=[
                'new_enquiry', 'customer_verification', 'case_investigation',
                'eligibility_assessment', 'service_agreement', 'documents_collected',
                'case_preparation', 'complaint_submitted', 'authority_response_pending',
                'follow_up',
            ]).order_by('-updated_at').first()
            if case:
                CaseCommunication.objects.create(
                    case=case, direction='incoming', channel='whatsapp',
                    counterparty=sender, subject=f'WhatsApp message from {customer.full_name}',
                    body=body,
                )
            return HttpResponse('OK', status=200)

        # Create chat message
        ChatMessage.objects.create(
            thread=thread,
            sender=customer.user,
            sender_role='customer',
            body=body,
            message_type=msg_type if msg_type in ['text', 'image', 'file', 'voice'] else 'text',
        )
        thread.touch()
        thread.staff_unread_count = (thread.staff_unread_count or 0) + 1
        thread.save(update_fields=['staff_unread_count'])

        # Also create CaseCommunication for audit
        CaseCommunication.objects.create(
            case=thread.case, direction='incoming', channel='whatsapp',
            counterparty=sender, subject=f'WhatsApp message on case {thread.case.case_id}',
            body=body,
        )
        log.info(f'Gupshup webhook: stored message from {sender} on case {thread.case.case_id}')
    except Exception as e:
        log.error(f'Gupshup webhook processing failed: {e}')

    return HttpResponse('OK', status=200)


@csrf_exempt
@require_POST
def msg91_delivery_webhook(request):
    """MSG91 delivery report webhook."""
    try:
        # MSG91 sends form-encoded data
        data = request.POST.dict() or json.loads(request.body.decode())
    except Exception:
        return HttpResponse('OK', status=200)

    message_id = data.get('messageId') or data.get('message_id', '')
    status = data.get('status', '').lower()  # delivered / failed / sent
    phone = data.get('mobiles') or data.get('phone', '')

    if message_id:
        from apps.notifications.models import Notification, NotificationStatus
        # Update notification if we have a matching message_id
        # Note: provider_message_id is stored on send
        try:
            n = Notification.objects.get(provider_message_id=message_id)
            n.status = NotificationStatus.DELIVERED if status == 'delivered' else n.status
            n.delivered_at = timezone.now() if status == 'delivered' else None
            n.provider_response.update({'delivery_status': status, 'delivery_data': data})
            n.save()
        except Notification.DoesNotExist:
            log.info(f'MSG91 delivery webhook: no notification for {message_id}')

    return HttpResponse('OK', status=200)


@csrf_exempt
@require_POST
def twilio_webhook(request):
    """Twilio inbound SMS + delivery reports."""
    from twilio.request_validator import RequestValidator
    from django.conf import settings

    # Validate signature (skip in DEBUG)
    if not settings.DEBUG:
        validator = RequestValidator(settings.TWILIO_CONFIG['AUTH_TOKEN'])
        signature = request.headers.get('X-Twilio-Signature', '')
        url = request.build_absolute_uri()
        if not validator.validate(url, request.POST.dict(), signature):
            log.warning('Twilio webhook signature invalid')
            return HttpResponse('Forbidden', status=403)

    message_sid = request.POST.get('MessageSid', '')
    from_phone = request.POST.get('From', '')
    to_phone = request.POST.get('To', '')
    body = request.POST.get('Body', '')
    message_status = request.POST.get('MessageStatus', '')  # for delivery reports

    # If body present — inbound message
    if body and from_phone:
        try:
            from apps.customers.models import Customer
            from apps.chat.models import ChatThread, ChatMessage
            from apps.cases.models import CaseCommunication, Case

            customer = Customer.objects.filter(phone=from_phone).first()
            if customer:
                thread = (
                    ChatThread.objects
                    .filter(customer=customer, is_active=True)
                    .order_by('-last_message_at')
                    .first()
                )
                if thread:
                    ChatMessage.objects.create(
                        thread=thread,
                        sender=customer.user,
                        sender_role='customer',
                        body=body,
                        message_type='text',
                    )
                    thread.touch()
                    thread.staff_unread_count = (thread.staff_unread_count or 0) + 1
                    thread.save(update_fields=['staff_unread_count'])
                else:
                    case = Case.objects.filter(customer=customer).order_by('-updated_at').first()
                    if case:
                        CaseCommunication.objects.create(
                            case=case, direction='incoming', channel='sms',
                            counterparty=from_phone, subject=f'Inbound SMS from {customer.full_name}',
                            body=body,
                        )
        except Exception as e:
            log.error(f'Twilio webhook processing failed: {e}')

    # If message_status present — delivery report
    if message_sid and message_status:
        from apps.notifications.models import Notification, NotificationStatus
        try:
            n = Notification.objects.get(provider_message_id=message_sid)
            status_map = {
                'delivered': NotificationStatus.DELIVERED,
                'sent': NotificationStatus.SENT,
                'failed': NotificationStatus.FAILED,
                'undelivered': NotificationStatus.FAILED,
            }
            if message_status in status_map:
                n.status = status_map[message_status]
                if message_status == 'delivered':
                    n.delivered_at = timezone.now()
                n.save()
        except Notification.DoesNotExist:
            pass

    return HttpResponse('OK', status=200)
