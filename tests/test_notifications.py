"""Tests for notification dispatcher."""
import pytest
from unittest.mock import patch, MagicMock
from apps.notifications.models import Notification, NotificationStatus, NotificationTemplate
from apps.notifications.dispatcher import NotificationDispatcher, NotificationPayload, NotificationChannel


@pytest.mark.django_db
class TestNotificationDispatcher:
    def test_dispatch_creates_notification(self, tenant):
        with patch('apps.notifications.dispatcher._send_notification.delay') as mock:
            n = NotificationDispatcher.dispatch_async(
                channel=NotificationChannel.SMS,
                payload=NotificationPayload(
                    to='+919999900001', template_id='otp',
                    context={'otp': '123456'},
                    tenant_id=tenant.id,
                ),
            )
            assert n.pk is not None
            assert n.status == NotificationStatus.QUEUED
            assert n.to == '+919999900001'
            mock.assert_called_once_with(n.id)

    def test_send_now_msg91_sandbox(self, tenant):
        """In test mode, MSG91 adapter returns success when AUTH_KEY not set."""
        n = Notification.objects.create(
            tenant=tenant, channel=NotificationChannel.SMS,
            to='+919999900001', template_id='otp',
            subject='', body='Test OTP 123456',
            status=NotificationStatus.QUEUED,
        )
        result = NotificationDispatcher.send_now(n.id)
        n.refresh_from_db()
        assert n.status == NotificationStatus.SENT
        assert n.provider == 'msg91'

    def test_template_render(self):
        tpl = NotificationTemplate.objects.create(
            code='test_template', channel=NotificationChannel.SMS,
            name='Test', body_template='Hello {name}, your code is {code}',
        )
        rendered = tpl.render({'name': 'Rahul', 'code': '1234'})
        assert rendered['body'] == 'Hello Rahul, your code is 1234'

    def test_template_render_missing_var_keeps_template(self):
        tpl = NotificationTemplate.objects.create(
            code='test_missing', channel=NotificationChannel.SMS,
            name='Test', body_template='Hello {name}, code {code}',
        )
        rendered = tpl.render({'name': 'Rahul'})  # missing 'code'
        # Should fall back to template string on KeyError
        assert 'Hello' in rendered['body']
