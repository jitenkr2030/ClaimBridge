"""Customer serializers + API."""
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import IsOwnerOrStaff, IsStaff
from apps.tenants.middleware import get_current_tenant
from .models import Customer, CustomerConsent, CustomerBankAccount, CustomerFeedback, CaseManagerRating


class CustomerBankAccountSerializer(serializers.ModelSerializer):
    account_number_masked = serializers.ReadOnlyField()
    class Meta:
        model = CustomerBankAccount
        fields = [
            'id', 'customer', 'bank_name', 'branch_name', 'account_number_masked',
            'ifsc', 'account_type', 'is_primary', 'is_lien_marked', 'is_frozen', 'created_at',
        ]
        read_only_fields = ['account_number_enc', 'is_lien_marked', 'is_frozen', 'created_at']


class CustomerConsentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerConsent
        fields = ['id', 'customer', 'consent_type', 'version', 'consented_at',
                  'ip_address', 'user_agent', 'withdrawn_at']
        read_only_fields = ['consented_at', 'ip_address', 'user_agent']


class CustomerSerializer(serializers.ModelSerializer):
    phone = serializers.ReadOnlyField()
    cases_count = serializers.IntegerField(source='cases.count', read_only=True)
    assigned_manager_name = serializers.CharField(source='assigned_case_manager.user.full_name', read_only=True, default='')

    class Meta:
        model = Customer
        fields = [
            'id', 'user', 'tenant', 'full_name', 'phone', 'email', 'alt_phone',
            'date_of_birth', 'gender',
            'address_line1', 'address_line2', 'city', 'state', 'pincode',
            'kyc_status', 'pan_number', 'aadhaar_last4', 'kyc_verified_at',
            'total_claims_count', 'total_claim_amount', 'total_recovered_amount', 'outstanding_amount',
            'preferred_language', 'assigned_case_manager', 'assigned_manager_name',
            'preferred_branch', 'is_active', 'created_at',
            'cases_count',
            'family_representative_name', 'family_representative_phone', 'family_representative_relation',
        ]
        read_only_fields = [
            'tenant', 'total_claims_count', 'total_claim_amount', 'total_recovered_amount',
            'outstanding_amount', 'kyc_verified_at', 'assigned_case_manager', 'is_active', 'created_at',
        ]


class CustomerViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    owner_field = 'user'
    filterset_fields = ['kyc_status', 'state', 'assigned_case_manager', 'preferred_branch']
    search_fields = ['full_name', 'phone', 'email', 'pan_number']

    def get_queryset(self):
        user = self.request.user
        qs = Customer.objects.select_related('user', 'tenant', 'assigned_case_manager')
        from apps.accounts.models import Role, STAFF_ROLES
        if user.role == Role.CUSTOMER:
            return qs.filter(user=user)
        # Staff: scope to tenant
        tenant = get_current_tenant()
        if tenant:
            qs = qs.filter(tenant=tenant)
        return qs


class CustomerConsentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CustomerConsentSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    owner_field = 'customer'
    queryset = CustomerConsent.objects.all()

    def get_queryset(self):
        user = self.request.user
        from apps.accounts.models import Role
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(customer__user=user)
        return self.queryset.filter(customer__tenant=get_current_tenant())


class CustomerBankAccountViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerBankAccountSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    owner_field = 'customer'
    queryset = CustomerBankAccount.objects.all()

    def get_queryset(self):
        user = self.request.user
        from apps.accounts.models import Role
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(customer__user=user)
        return self.queryset.filter(customer__tenant=get_current_tenant())

    def perform_create(self, serializer):
        """Auto-encrypt account number if provided in plain text."""
        plain = self.request.data.get('account_number_plain', '')
        instance = serializer.save()
        if plain:
            instance.set_account_number(plain)
            instance.save()


class CustomerFeedbackSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    resolved_by_name = serializers.CharField(source='resolved_by.user.full_name', read_only=True, default='')
    class Meta:
        model = CustomerFeedback
        fields = '__all__'
        read_only_fields = ['customer', 'is_escalated', 'is_resolved',
                            'resolved_at', 'resolved_by', 'resolution_notes', 'created_at']


class CustomerFeedbackViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerFeedbackSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    owner_field = 'customer'
    queryset = CustomerFeedback.objects.all()
    filterset_fields = ['feedback_type', 'is_escalated', 'is_resolved', 'case']
    search_fields = ['subject', 'body']

    def get_queryset(self):
        user = self.request.user
        from apps.accounts.models import Role, STAFF_ROLES
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(customer__user=user)
        tenant = get_current_tenant()
        if tenant:
            return self.queryset.filter(customer__tenant=tenant)
        return self.queryset.none()

    def perform_create(self, serializer):
        customer = self.request.user.customer_profile
        serializer.save(customer=customer)

    @action(detail=True, methods=['post'])
    def escalate(self, request, pk=None):
        f = self.get_object()
        f.is_escalated = True
        f.save()
        return Response(self.get_serializer(f).data)

    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        f = self.get_object()
        f.is_resolved = True
        f.resolved_at = __import__('django.utils.timezone').timezone.now()
        f.resolved_by = getattr(request.user, 'employee', None)
        f.resolution_notes = request.data.get('notes', '')
        f.save()
        return Response(self.get_serializer(f).data)


class CaseManagerRatingSerializer(serializers.ModelSerializer):
    class Meta:
        model = CaseManagerRating
        fields = '__all__'
        read_only_fields = ['customer', 'created_at']


class CaseManagerRatingViewSet(viewsets.ModelViewSet):
    serializer_class = CaseManagerRatingSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = CaseManagerRating.objects.all()
    filterset_fields = ['case_manager', 'overall_rating']

    def get_queryset(self):
        return self.queryset.filter(case_manager__tenant=get_current_tenant())
