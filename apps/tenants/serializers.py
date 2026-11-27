"""Tenant serializers + API."""
from rest_framework import serializers, viewsets, mixins
from rest_framework.permissions import IsAuthenticated
from .models import Tenant, TenantMembership
from apps.accounts.permissions import IsSuperAdmin


class TenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = [
            'id', 'name', 'legal_name', 'slug', 'status', 'plan',
            'primary_contact_name', 'primary_contact_phone', 'primary_contact_email',
            'city', 'state', 'gst_number', 'pan', 'logo', 'primary_color',
            'support_email', 'support_phone', 'is_internal',
            'service_categories', 'enabled_modules',
            'trial_ends_at', 'created_at',
        ]
        read_only_fields = ['id', 'slug', 'created_at', 'is_internal']


class TenantMembershipSerializer(serializers.ModelSerializer):
    user_phone = serializers.CharField(source='user.phone', read_only=True)
    user_name = serializers.CharField(source='user.full_name', read_only=True)

    class Meta:
        model = TenantMembership
        fields = [
            'id', 'tenant', 'user', 'user_phone', 'user_name',
            'role_override', 'is_default', 'joined_at', 'status',
        ]
        read_only_fields = ['tenant', 'joined_at']


class TenantViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin,
                     viewsets.GenericViewSet):
    """Tenants are read-only for non-super-admins."""
    serializer_class = TenantSerializer
    permission_classes = [IsAuthenticated]
    queryset = Tenant.objects.all()

    def get_queryset(self):
        user = self.request.user
        if user.role == 'super_admin':
            return Tenant.objects.all()
        return Tenant.objects.filter(id=user.tenant_id) | Tenant.objects.filter(memberships__user=user)
