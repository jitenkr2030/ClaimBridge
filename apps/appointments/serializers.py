from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import IsOwnerOrStaff, IsStaff
from apps.tenants.middleware import get_current_tenant
from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):
    case_id = serializers.CharField(source='case.case_id', read_only=True)
    class Meta:
        model = Appointment
        fields = '__all__'
        read_only_fields = ['tenant', 'reminder_sent_at', 'created_at']


class AppointmentViewSet(viewsets.ModelViewSet):
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]
    queryset = Appointment.objects.all()
    filterset_fields = ['case', 'appointment_type', 'is_completed']
    search_fields = ['title', 'location', 'authority']

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        tenant = get_current_tenant()
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(case__customer__user=user)
        if user.role in STAFF_ROLES and tenant:
            return self.queryset.filter(tenant=tenant)
        if user.role == Role.ADVOCATE:
            return self.queryset.filter(case__assigned_advocate__user=user)
        return self.queryset.none()
