"""Payments API — initiate, webhook, status."""
import json
import logging
from decimal import Decimal
from rest_framework import serializers, viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.db import transaction
from django.http import HttpResponse
from apps.accounts.permissions import IsOwnerOrStaff
from apps.accounts.models import Role
from apps.tenants.middleware import get_current_tenant
from .models import Payment, PaymentStatus
from .cashfree import CashfreeClient, CashfreeError

log = logging.getLogger(__name__)


class PaymentSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    invoice_number = serializers.CharField(source='invoice.invoice_number', read_only=True, default='')

    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ['payment_id', 'cashfree_order_id', 'cashfree_payment_id',
                            'tenant', 'status', 'payment_method', 'payment_details',
                            'error_code', 'error_message', 'initiated_at', 'completed_at',
                            'refunded_at', 'created_at', 'updated_at']


class PaymentInitiateSerializer(serializers.Serializer):
    invoice_id = serializers.IntegerField(required=False)
    case_id = serializers.IntegerField(required=False)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)


class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    owner_field = 'customer'
    queryset = Payment.objects.all()
    filterset_fields = ['status', 'case', 'invoice']

    def get_queryset(self):
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(customer__user=user)
        tenant = get_current_tenant()
        if tenant:
            return self.queryset.filter(tenant=tenant)
        return self.queryset.none()

    @action(detail=False, methods=['post'])
    def initiate(self, request):
        """POST /api/payments/initiate {invoice_id?, case_id?, amount?}"""
        s = PaymentInitiateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = s.validated_data
        user = request.user
        if user.role != Role.CUSTOMER:
            return Response({'detail': 'Only customers can initiate payments.'}, status=400)
        try:
            customer = user.customer_profile
        except Exception:
            return Response({'detail': 'Customer profile not set up.'}, status=400)

        invoice = None
        amount = data.get('amount')
        if data.get('invoice_id'):
            from apps.billing.models import Invoice
            invoice = Invoice.objects.get(id=data['invoice_id'], customer=customer)
            amount = invoice.amount_due
        elif not amount:
            return Response({'detail': 'Provide invoice_id or amount.'}, status=400)

        if Decimal(amount) <= 0:
            return Response({'detail': 'Amount must be > 0.'}, status=400)

        tenant = get_current_tenant() or customer.tenant
        payment_id = Payment.generate_payment_id()
        cashfree_order_id = payment_id.replace('-', '')

        payment = Payment.objects.create(
            payment_id=payment_id,
            tenant=tenant, customer=customer,
            invoice=invoice, case=getattr(invoice, 'case', None) if invoice else None,
            amount=Decimal(amount),
            status=PaymentStatus.INITIATED,
        )

        try:
            client = CashfreeClient()
            result = client.create_order(
                order_id=cashfree_order_id,
                amount=Decimal(amount),
                customer_id=str(customer.id),
                customer_phone=customer.phone,
                customer_email=customer.email or '',
                description=f'ClaimBridge service fee — {payment_id}',
            )
            payment.cashfree_order_id = result.get('order_id', cashfree_order_id)
            payment.status = PaymentStatus.PENDING
            payment.save()
            return Response({
                'payment_id': payment.payment_id,
                'order_id': payment.cashfree_order_id,
                'payment_session_id': result.get('payment_session_id'),
                'order_status': result.get('order_status', 'ACTIVE'),
                'amount': str(payment.amount),
                'currency': payment.currency,
                '_sandbox': result.get('_sandbox', False),
            })
        except CashfreeError as e:
            payment.mark_failed(error_code='CREATE_ORDER_FAILED', error_message=str(e))
            return Response({'detail': str(e)}, status=400)


@api_view(['POST'])
@permission_classes([AllowAny])
def cashfree_webhook(request):
    """Cashfree webhook — signature verified, then payment marked success/failed."""
    raw = request.body
    signature = request.headers.get('x-webhook-signature', '')
    timestamp = request.headers.get('x-webhook-timestamp', '')
    client = CashfreeClient()
    if not client.verify_webhook_signature(raw, signature, timestamp):
        log.warning('Cashfree webhook signature mismatch')
        return HttpResponse('Bad signature', status=400)
    try:
        data = json.loads(raw.decode())
    except Exception:
        return HttpResponse('Bad JSON', status=400)
    event = data.get('type', '')
    payload = data.get('data', {})
    order_id = payload.get('order', {}).get('order_id') or payload.get('order_id')
    if not order_id:
        return HttpResponse('No order_id', status=200)
    try:
        payment = Payment.objects.get(cashfree_order_id=order_id)
    except Payment.DoesNotExist:
        log.warning(f'Cashfree webhook: payment not found for order_id={order_id}')
        return HttpResponse('OK', status=200)
    new_status = payload.get('payment', {}).get('payment_status') or payload.get('order', {}).get('order_status')
    cf_payment_id = payload.get('payment', {}).get('cf_payment_id', '')
    method = payload.get('payment', {}).get('payment_method', '')
    if new_status == 'SUCCESS' or event == 'PAYMENT_SUCCESS':
        payment.mark_success(cashfree_payment_id=cf_payment_id, payment_method=method, details=payload)
    elif new_status in ('FAILED', 'CANCELLED') or event in ('PAYMENT_FAILED', 'PAYMENT_CANCELLED'):
        payment.mark_failed(error_code=str(new_status), error_message=event)
    return HttpResponse('OK', status=200)
