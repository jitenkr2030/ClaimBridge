from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from apps.tenants.middleware import get_current_tenant
from .models import LoanDisputeDetail


class LoanDisputeDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoanDisputeDetail
        fields = '__all__'
        read_only_fields = ['created_at']


class LoanDisputeDetailViewSet(viewsets.ModelViewSet):
    serializer_class = LoanDisputeDetailSerializer
    permission_classes = [IsAuthenticated]
    queryset = LoanDisputeDetail.objects.all()

    def get_queryset(self):
        from apps.accounts.models import Role
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(case__customer__user=user)
        tenant = get_current_tenant()
        if tenant:
            return self.queryset.filter(case__tenant=tenant)
        return self.queryset.none()
