from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import IsStaff, IsOwnerOrStaff
from apps.tenants.middleware import get_current_tenant
from .models import BankLienCaseDetail, LienTransaction, IssuingAuthority, RestrictionType


class LienTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = LienTransaction
        fields = '__all__'
        read_only_fields = ['created_at']


class BankLienCaseDetailSerializer(serializers.ModelSerializer):
    transactions = LienTransactionSerializer(many=True, read_only=True)
    class Meta:
        model = BankLienCaseDetail
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at', 'available_balance_after_restriction']


class IssuingAuthoritySerializer(serializers.ModelSerializer):
    class Meta:
        model = IssuingAuthority
        fields = '__all__'


class BankLienCaseDetailViewSet(viewsets.ModelViewSet):
    serializer_class = BankLienCaseDetailSerializer
    permission_classes = [IsAuthenticated]
    queryset = BankLienCaseDetail.objects.all()
    filterset_fields = ['restriction_type', 'investigation_status', 'issuing_authority_type']

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(case__customer__user=user)
        tenant = get_current_tenant()
        if tenant:
            return self.queryset.filter(case__tenant=tenant)
        return self.queryset.none()


class LienTransactionViewSet(viewsets.ModelViewSet):
    serializer_class = LienTransactionSerializer
    permission_classes = [IsAuthenticated]
    queryset = LienTransaction.objects.all()
    filterset_fields = ['lien_case', 'is_explained', 'is_suspicious', 'channel']

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(lien_case__case__customer__user=user)
        tenant = get_current_tenant()
        if tenant:
            return self.queryset.filter(lien_case__case__tenant=tenant)
        return self.queryset.none()


class IssuingAuthorityViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = IssuingAuthoritySerializer
    permission_classes = [IsAuthenticated]
    queryset = IssuingAuthority.objects.filter(is_active=True)
    filterset_fields = ['authority_type', 'state']
    search_fields = ['name', 'city', 'nodal_officer_name']
