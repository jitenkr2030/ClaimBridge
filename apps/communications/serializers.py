from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import IsStaff
from apps.tenants.middleware import get_current_tenant
from .models import CommunicationTemplate, DraftCorrespondence


class CommunicationTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CommunicationTemplate
        fields = '__all__'


class DraftCorrespondenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = DraftCorrespondence
        fields = '__all__'
        read_only_fields = ['created_by', 'reviewed_by', 'approved_by', 'sent_at',
                            'ai_request_log', 'created_at', 'updated_at']


class CommunicationTemplateViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CommunicationTemplateSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = CommunicationTemplate.objects.filter(is_active=True)
    filterset_fields = ['template_type']
    search_fields = ['name', 'code', 'body_template']


class DraftCorrespondenceViewSet(viewsets.ModelViewSet):
    serializer_class = DraftCorrespondenceSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = DraftCorrespondence.objects.all()
    filterset_fields = ['case', 'status', 'template']

    def get_queryset(self):
        tenant = get_current_tenant()
        if tenant:
            return self.queryset.filter(case__tenant=tenant)
        return self.queryset.none()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
