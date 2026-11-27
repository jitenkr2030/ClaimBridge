from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import IsSuperAdmin, IsStaff
from apps.tenants.middleware import get_current_tenant
from .models import AuditAction, DataSubjectRequest, DataBreachReport


class AuditActionSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source='actor.full_name', read_only=True, default='System')
    class Meta:
        model = AuditAction
        fields = '__all__'


class DataSubjectRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataSubjectRequest
        fields = '__all__'
        read_only_fields = ['tenant', 'deadline_at', 'handled_by', 'completed_at']


class DataBreachReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataBreachReport
        fields = '__all__'
        read_only_fields = ['tenant', 'reported_by']


class AuditActionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditActionSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = AuditAction.objects.all()
    filterset_fields = ['action', 'target_type', 'actor']
    search_fields = ['description', 'target_id']

    def get_queryset(self):
        tenant = get_current_tenant()
        return self.queryset.filter(tenant=tenant) if tenant else self.queryset.none()


class DataSubjectRequestViewSet(viewsets.ModelViewSet):
    serializer_class = DataSubjectRequestSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = DataSubjectRequest.objects.all()
    filterset_fields = ['status', 'request_type']

    def get_queryset(self):
        tenant = get_current_tenant()
        return self.queryset.filter(tenant=tenant) if tenant else self.queryset.none()


class DataBreachReportViewSet(viewsets.ModelViewSet):
    serializer_class = DataBreachReportSerializer
    permission_classes = [IsAuthenticated, IsSuperAdmin]
    queryset = DataBreachReport.objects.all()

    def get_queryset(self):
        tenant = get_current_tenant()
        return self.queryset.filter(tenant=tenant) if tenant else self.queryset.none()
