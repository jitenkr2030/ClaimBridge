from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.accounts.permissions import IsStaff, IsOwnerOrStaff
from apps.tenants.middleware import get_current_tenant
from .models import CallbackRequest, SupportTicket, FaqArticle


class CallbackRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = CallbackRequest
        fields = '__all__'
        read_only_fields = ['tenant', 'is_scheduled', 'scheduled_at', 'handled_by',
                            'completed_at', 'created_at']


class SupportTicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportTicket
        fields = '__all__'
        read_only_fields = ['tenant', 'updated_at', 'resolved_at']


class FaqArticleSerializer(serializers.ModelSerializer):
    class Meta:
        model = FaqArticle
        fields = '__all__'


class CallbackRequestViewSet(viewsets.ModelViewSet):
    serializer_class = CallbackRequestSerializer
    permission_classes = [IsAuthenticated]
    queryset = CallbackRequest.objects.all()
    filterset_fields = ['is_scheduled', 'handled_by']

    def get_queryset(self):
        user = self.request.user
        from apps.accounts.models import Role, STAFF_ROLES
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(phone=user.phone)
        tenant = get_current_tenant()
        return self.queryset.filter(tenant=tenant) if tenant else self.queryset.none()

    def perform_create(self, serializer):
        tenant = get_current_tenant()
        serializer.save(tenant=tenant)


class SupportTicketViewSet(viewsets.ModelViewSet):
    serializer_class = SupportTicketSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    owner_field = 'customer'
    queryset = SupportTicket.objects.all()
    filterset_fields = ['status', 'priority', 'assigned_to']

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(customer__user=user)
        tenant = get_current_tenant()
        return self.queryset.filter(tenant=tenant) if tenant else self.queryset.none()

    def perform_create(self, serializer):
        tenant = get_current_tenant()
        serializer.save(tenant=tenant)


class FaqArticleViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = FaqArticleSerializer
    permission_classes = [AllowAny]
    queryset = FaqArticle.objects.filter(is_published=True)
    filterset_fields = ['category']
    search_fields = ['question', 'answer']
