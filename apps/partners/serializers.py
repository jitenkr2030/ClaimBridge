from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import IsStaff, IsPartner
from apps.tenants.middleware import get_current_tenant
from .models import Partner, PartnerReferral


class PartnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Partner
        fields = '__all__'
        read_only_fields = ['tenant', 'onboarded_at', 'created_at']


class PartnerReferralSerializer(serializers.ModelSerializer):
    class Meta:
        model = PartnerReferral
        fields = '__all__'
        read_only_fields = ['referral_code', 'commission_paid', 'commission_paid_at']


class PartnerViewSet(viewsets.ModelViewSet):
    serializer_class = PartnerSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = Partner.objects.all()
    filterset_fields = ['is_active', 'partner_type']
    search_fields = ['organisation_name', 'contact_name', 'contact_phone']

    def get_queryset(self):
        tenant = get_current_tenant()
        return self.queryset.filter(tenant=tenant) if tenant else self.queryset.none()


class PartnerReferralViewSet(viewsets.ModelViewSet):
    serializer_class = PartnerReferralSerializer
    permission_classes = [IsAuthenticated]
    queryset = PartnerReferral.objects.all()
    filterset_fields = ['partner', 'commission_paid']

    def get_queryset(self):
        user = self.request.user
        from apps.accounts.models import Role, STAFF_ROLES
        tenant = get_current_tenant()
        if user.role == Role.PARTNER:
            return self.queryset.filter(partner__user=user)
        if user.role in STAFF_ROLES and tenant:
            return self.queryset.filter(partner__tenant=tenant)
        return self.queryset.none()
