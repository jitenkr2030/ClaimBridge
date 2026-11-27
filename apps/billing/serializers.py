"""Billing serializers + API."""
from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import IsOwnerOrStaff, IsStaff
from apps.tenants.middleware import get_current_tenant
from .models import Invoice, InvoiceStatus


class InvoiceSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    case_id = serializers.CharField(source='case.case_id', read_only=True, default='')

    class Meta:
        model = Invoice
        fields = '__all__'
        read_only_fields = ['invoice_number', 'tenant', 'gst_amount', 'total_amount',
                            'amount_paid', 'amount_due', 'issued_at', 'paid_at',
                            'cancelled_at', 'created_at', 'updated_at']


class InvoiceViewSet(viewsets.ModelViewSet):
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    owner_field = 'customer'
    filterset_fields = ['status', 'invoice_type', 'case', 'customer', 'advocate']
    search_fields = ['invoice_number', 'case__case_id', 'customer__full_name']

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        tenant = get_current_tenant()
        qs = Invoice.objects.select_related('customer', 'case', 'tenant')
        if user.role == Role.CUSTOMER:
            return qs.filter(customer__user=user)
        if user.role in STAFF_ROLES and tenant:
            return qs.filter(tenant=tenant)
        if user.role == Role.ADVOCATE:
            return qs.filter(advocate__user=user)
        return qs.none()

    def perform_create(self, serializer):
        customer = serializer.validated_data['customer']
        tenant = customer.tenant
        invoice_number = Invoice.generate_invoice_number(tenant)
        invoice = serializer.save(tenant=tenant, invoice_number=invoice_number)
        invoice.compute_totals()
        invoice.save()
