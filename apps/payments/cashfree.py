"""
Cashfree Payment Gateway integration.
Docs: https://docs.cashfree.com/docs/payments-gateway

Implements:
- create_order(amount, customer, return_url, notify_url) -> {order_id, payment_session_id}
- verify_webhook_signature(raw_body, signature, timestamp) -> bool
- get_payment_status(order_id) -> {status, payment_id, method}
"""
import hashlib
import hmac
import json
import logging
import uuid
from decimal import Decimal
import httpx
from django.conf import settings

log = logging.getLogger(__name__)


class CashfreeError(Exception):
    pass


class CashfreeClient:
    """Sync client wrapping the Cashfree Payments API (2023-08-01)."""

    def __init__(self):
        cfg = settings.CASHFREE
        self.app_id = cfg['APP_ID']
        self.secret_key = cfg['SECRET_KEY']
        self.base_url = cfg['BASE_URL']
        self.api_version = cfg['API_VERSION']
        self.return_url = cfg['RETURN_URL']
        self.notify_url = cfg['NOTIFY_URL']
        self.is_configured = bool(self.app_id and self.secret_key)

    def _headers(self):
        return {
            'Content-Type': 'application/json',
            'x-api-version': self.api_version,
            'x-client-id': self.app_id,
            'x-client-secret': self.secret_key,
        }

    def create_order(self, *, order_id: str, amount: Decimal, customer_id: str,
                     customer_phone: str, customer_email: str,
                     return_url: str = None, notify_url: str = None,
                     description: str = 'ClaimBridge Service Fee') -> dict:
        """Create a Cashfree order. Returns payment_session_id + order_id."""
        if not self.is_configured:
            # Sandbox/dev fallback — return a fake session
            return {
                'order_id': order_id,
                'payment_session_id': f'sandbox-session-{order_id}',
                'order_status': 'ACTIVE',
                '_sandbox': True,
            }
        payload = {
            'order_id': order_id,
            'order_amount': float(amount),
            'order_currency': 'INR',
            'customer_details': {
                'customer_id': customer_id,
                'customer_phone': customer_phone.lstrip('+'),
                'customer_email': customer_email or 'noemail@claimbridge.in',
            },
            'order_meta': {
                'return_url': return_url or self.return_url,
                'notify_url': notify_url or self.notify_url,
                'payment_methods': 'cc,dc,upi,nb,wallet',
            },
            'order_note': description,
        }
        try:
            r = httpx.post(
                f'{self.base_url}/pg/orders',
                headers=self._headers(),
                json=payload,
                timeout=30,
            )
            data = r.json()
            if r.status_code in (200, 201):
                return data
            raise CashfreeError(f"Cashfree create_order failed: {data.get('message', r.text)}")
        except httpx.HTTPError as e:
            raise CashfreeError(f'HTTP error: {e}') from e

    def verify_webhook_signature(self, raw_body: bytes, signature: str, timestamp: str) -> bool:
        """Cashfree webhook signature: HMAC-SHA256 of timestamp + raw_body."""
        if not self.is_configured:
            return True  # sandbox
        msg = timestamp.encode() + raw_body
        expected = hmac.new(self.secret_key.encode(), msg, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)

    def get_order_status(self, order_id: str) -> dict:
        if not self.is_configured:
            return {'order_status': 'PAID', '_sandbox': True, 'order_id': order_id}
        try:
            r = httpx.get(
                f'{self.base_url}/pg/orders/{order_id}',
                headers=self._headers(),
                timeout=15,
            )
            return r.json()
        except httpx.HTTPError as e:
            raise CashfreeError(f'HTTP error: {e}') from e
