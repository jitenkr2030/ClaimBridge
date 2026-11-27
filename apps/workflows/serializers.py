from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from django.db import models
from apps.accounts.permissions import IsStaff
from apps.tenants.middleware import get_current_tenant
from .models import Workflow, WorkflowStep, CaseWorkflowInstance


class WorkflowStepSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkflowStep
        fields = '__all__'


class WorkflowSerializer(serializers.ModelSerializer):
    steps = WorkflowStepSerializer(many=True, read_only=True)
    class Meta:
        model = Workflow
        fields = '__all__'


class WorkflowViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = WorkflowSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = Workflow.objects.filter(is_active=True)
    filterset_fields = ['service_category', 'is_default']

    def get_queryset(self):
        tenant = get_current_tenant()
        if tenant:
            return self.queryset.filter(models.Q(tenant=tenant) | models.Q(tenant__isnull=True))
        return self.queryset.filter(tenant__isnull=True)
