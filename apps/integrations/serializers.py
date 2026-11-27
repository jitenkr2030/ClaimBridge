from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import IsStaff, IsOwnerOrStaff
from apps.tenants.middleware import get_current_tenant
from .models import GovernmentAuthority, AuthoritySubmission


class GovernmentAuthoritySerializer(serializers.ModelSerializer):
    class Meta:
        model = GovernmentAuthority
        fields = '__all__'


class AuthoritySubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuthoritySubmission
        fields = '__all__'
        read_only_fields = ['created_at']


class GovernmentAuthorityViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = GovernmentAuthoritySerializer
    permission_classes = [IsAuthenticated]
    queryset = GovernmentAuthority.objects.filter(is_active=True)
    filterset_fields = ['category', 'jurisdiction']
    search_fields = ['name', 'short_name', 'description']


class AuthoritySubmissionViewSet(viewsets.ModelViewSet):
    serializer_class = AuthoritySubmissionSerializer
    permission_classes = [IsAuthenticated]
    queryset = AuthoritySubmission.objects.all()
    filterset_fields = ['case', 'authority', 'status']

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(case__customer__user=user)
        tenant = get_current_tenant()
        return self.queryset.filter(case__tenant=tenant) if tenant else self.queryset.none()
