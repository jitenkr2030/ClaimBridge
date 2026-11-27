"""Staff serializers + API."""
from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import IsStaff, IsSuperAdmin
from apps.tenants.middleware import get_current_tenant
from .models import Branch, Employee, WorkloadSnapshot


class BranchSerializer(serializers.ModelSerializer):
    manager_name = serializers.CharField(source='manager.user.full_name', read_only=True, default='')

    class Meta:
        model = Branch
        fields = ['id', 'tenant', 'name', 'code', 'address_line1', 'address_line2',
                  'city', 'state', 'pincode', 'phone', 'email', 'manager', 'manager_name',
                  'is_active', 'created_at']
        read_only_fields = ['tenant', 'created_at']


class EmployeeSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='user.full_name', read_only=True)
    phone = serializers.CharField(source='user.phone', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    role = serializers.CharField(source='user.role', read_only=True)

    class Meta:
        model = Employee
        fields = ['id', 'user', 'tenant', 'branch', 'name', 'phone', 'email', 'role',
                  'employee_code', 'designation', 'department', 'date_of_joining',
                  'date_of_leaving', 'is_active', 'active_cases_count',
                  'resolved_cases_count', 'avg_resolution_days',
                  'specialisations', 'languages', 'created_at']
        read_only_fields = ['tenant', 'active_cases_count', 'resolved_cases_count',
                            'avg_resolution_days', 'created_at']


class BranchViewSet(viewsets.ModelViewSet):
    serializer_class = BranchSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = Branch.objects.all()
    filterset_fields = ['is_active', 'state']
    search_fields = ['name', 'code', 'city']

    def get_queryset(self):
        tenant = get_current_tenant()
        return self.queryset.filter(tenant=tenant) if tenant else self.queryset.none()


class EmployeeViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = Employee.objects.select_related('user', 'tenant', 'branch')
    filterset_fields = ['branch', 'is_active', 'department']
    search_fields = ['employee_code', 'user__phone', 'user__first_name', 'user__last_name']

    def get_queryset(self):
        tenant = get_current_tenant()
        return self.queryset.filter(tenant=tenant) if tenant else self.queryset.none()
