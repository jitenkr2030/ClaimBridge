"""Notifications API."""
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.accounts.permissions import IsStaff
from apps.tenants.middleware import get_current_tenant
from .models import Notification, NotificationTemplate


class NotificationTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationTemplate
        fields = '__all__'


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = '__all__'


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    queryset = Notification.objects.all()
    filterset_fields = ['channel', 'status', 'case', 'customer']

    def get_queryset(self):
        user = self.request.user
        from apps.accounts.models import Role, STAFF_ROLES
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(customer__user=user)
        tenant = get_current_tenant()
        if tenant and user.role in STAFF_ROLES:
            return self.queryset.filter(tenant=tenant)
        return self.queryset.none()


class NotificationTemplateViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationTemplateSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = NotificationTemplate.objects.filter(active=True)
