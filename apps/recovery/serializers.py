from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import IsOwnerOrStaff, IsStaff
from apps.tenants.middleware import get_current_tenant
from .models import RecoveryTransaction, Settlement


class RecoveryTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecoveryTransaction
        fields = '__all__'
        read_only_fields = ['tenant', 'verified_by', 'verified_at', 'created_at']


class SettlementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Settlement
        fields = '__all__'
        read_only_fields = ['created_at']


class RecoveryTransactionViewSet(viewsets.ModelViewSet):
    serializer_class = RecoveryTransactionSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    owner_field = 'customer'
    queryset = RecoveryTransaction.objects.all()
    filterset_fields = ['case', 'customer', 'is_partial', 'verified_at']

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(customer__user=user)
        tenant = get_current_tenant()
        if tenant:
            return self.queryset.filter(tenant=tenant)
        return self.queryset.none()


class SettlementViewSet(viewsets.ModelViewSet):
    serializer_class = SettlementSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = Settlement.objects.all()
    filterset_fields = ['case']

    def get_queryset(self):
        tenant = get_current_tenant()
        if tenant:
            return self.queryset.filter(case__tenant=tenant)
        return self.queryset.none()
