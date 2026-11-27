"""Advocates API serializers + views."""
from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import IsStaff, IsAdvocate
from apps.tenants.middleware import get_current_tenant
from .models import Advocate, AdvocateClientAuthorisation


class AdvocateSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='user.full_name', read_only=True)
    phone = serializers.CharField(source='user.phone', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = Advocate
        fields = [
            'id', 'user', 'tenant', 'name', 'phone', 'email',
            'bar_enrolment_number', 'bar_council_state', 'enrolment_date',
            'bar_verification_status', 'practice_location',
            'primary_specialisation', 'secondary_specialisations',
            'courts_of_appearance', 'languages',
            'is_accepting_cases', 'typical_response_hours', 'is_active',
            'consultation_fee', 'drafting_fee', 'appearance_fee_per_hearing',
            'assigned_cases_count', 'completed_cases_count',
        ]
        read_only_fields = ['tenant', 'bar_verification_status', 'bar_verified_at',
                            'bar_verified_by', 'assigned_cases_count',
                            'completed_cases_count']


class AdvocateClientAuthorisationSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdvocateClientAuthorisation
        fields = ['id', 'advocate', 'customer', 'case', 'authorisation_type',
                  'scope', 'signed_at', 'expires_at', 'document', 'is_active', 'revoked_at']
        read_only_fields = ['revoked_at']


class AdvocateViewSet(viewsets.ModelViewSet):
    serializer_class = AdvocateSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = Advocate.objects.select_related('user', 'tenant')
    filterset_fields = ['is_active', 'is_accepting_cases', 'bar_verification_status',
                        'primary_specialisation']
    search_fields = ['bar_enrolment_number', 'user__phone', 'user__first_name']

    def get_queryset(self):
        tenant = get_current_tenant()
        return self.queryset.filter(tenant=tenant) if tenant else self.queryset.none()


class AdvocateClientAuthorisationViewSet(viewsets.ModelViewSet):
    serializer_class = AdvocateClientAuthorisationSerializer
    permission_classes = [IsAuthenticated]
    queryset = AdvocateClientAuthorisation.objects.all()
    filterset_fields = ['advocate', 'customer', 'case', 'is_active']

    def get_queryset(self):
        user = self.request.user
        from apps.accounts.models import Role, STAFF_ROLES
        tenant = get_current_tenant()
        if user.role == Role.ADVOCATE:
            return self.queryset.filter(advocate__user=user)
        if user.role in STAFF_ROLES and tenant:
            return self.queryset.filter(advocate__tenant=tenant)
        return self.queryset.none()
