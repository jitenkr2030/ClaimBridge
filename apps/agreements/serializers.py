"""Agreements API — sign, withdraw, list consents."""
from rest_framework import serializers, viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.utils import timezone
from apps.accounts.permissions import IsOwnerOrStaff, IsStaff
from apps.tenants.middleware import get_current_tenant
from .models import ServiceAgreement, DigitalConsent, AgreementTemplate


class AgreementTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgreementTemplate
        fields = '__all__'


class ServiceAgreementSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    case_id = serializers.CharField(source='case.case_id', read_only=True)

    class Meta:
        model = ServiceAgreement
        fields = '__all__'
        read_only_fields = ['customer', 'rendered_body', 'status', 'customer_signed_at',
                            'customer_signed_ip', 'customer_signed_user_agent',
                            'customer_signature_method', 'staff_prepared_by',
                            'staff_approved_by', 'approved_at', 'expires_at',
                            'withdrawn_at', 'created_at', 'updated_at']


class DigitalConsentSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(read_only=True)
    class Meta:
        model = DigitalConsent
        fields = '__all__'
        read_only_fields = ['customer', 'consented_at', 'ip_address', 'user_agent',
                            'withdrawn_at', 'withdrawal_reason', 'agreement', 'case']


class AgreementTemplateViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AgreementTemplateSerializer
    permission_classes = [IsAuthenticated]
    queryset = AgreementTemplate.objects.filter(is_active=True)
    filterset_fields = ['service_category', 'version']


class ServiceAgreementViewSet(viewsets.ModelViewSet):
    serializer_class = ServiceAgreementSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    owner_field = 'customer'
    queryset = ServiceAgreement.objects.all()
    filterset_fields = ['status', 'customer', 'case']

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(customer__user=user)
        tenant = get_current_tenant()
        if tenant and user.role in STAFF_ROLES:
            return self.queryset.filter(case__tenant=tenant)
        return self.queryset.none()

    @action(detail=True, methods=['post'])
    def sign(self, request, pk=None):
        """Customer signs the agreement (OTP-verified signature)."""
        agreement = self.get_object()
        if agreement.customer.user_id != request.user.id:
            return Response({'detail': 'Only the customer can sign'}, status=403)
        if agreement.status == 'signed':
            return Response({'detail': 'Already signed'}, status=400)
        ip = request.META.get('REMOTE_ADDR')
        ua = request.META.get('HTTP_USER_AGENT', '')
        method = request.data.get('method', 'otp')
        agreement.sign(ip=ip, user_agent=ua, method=method)
        return Response(ServiceAgreementSerializer(agreement).data)

    @action(detail=True, methods=['post'])
    def withdraw(self, request, pk=None):
        agreement = self.get_object()
        agreement.status = 'withdrawn'
        agreement.withdrawn_at = timezone.now()
        agreement.withdrawal_reason = request.data.get('reason', '')
        agreement.save()
        return Response(ServiceAgreementSerializer(agreement).data)


class DigitalConsentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DigitalConsentSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    owner_field = 'customer'
    queryset = DigitalConsent.objects.all()

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(customer__user=user)
        tenant = get_current_tenant()
        if tenant and user.role in STAFF_ROLES:
            return self.queryset.filter(customer__tenant=tenant)
        return self.queryset.none()

    @action(detail=True, methods=['post'])
    def withdraw(self, request, pk=None):
        consent = self.get_object()
        reason = request.data.get('reason', 'Customer withdrawal request')
        consent.withdraw(reason=reason)
        return Response(DigitalConsentSerializer(consent).data)
