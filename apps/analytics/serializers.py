"""Analytics serializers + API + CMS views."""
from decimal import Decimal
from django.db import models as db_models
from django.db.models import Count, Sum, Avg, F, Q
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.accounts.permissions import IsStaff
from apps.tenants.middleware import get_current_tenant
from apps.cases.models import Case, CaseStatus
from apps.billing.models import Invoice, InvoiceStatus
from apps.recovery.models import RecoveryTransaction
from .models import DashboardSnapshot


class DashboardSnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = DashboardSnapshot
        fields = '__all__'


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsStaff])
def live_dashboard(request):
    """GET /api/analytics/dashboard — live aggregated KPIs for current tenant."""
    tenant = get_current_tenant()
    if not tenant:
        return Response({'detail': 'No tenant context.'}, status=400)
    cases = Case.objects.filter(tenant=tenant)
    today = timezone.now().date()
    last_30 = timezone.now() - timezone.timedelta(days=30)

    open_statuses = [
        CaseStatus.NEW_ENQUIRY, CaseStatus.CUSTOMER_VERIFICATION,
        CaseStatus.CASE_INVESTIGATION, CaseStatus.ELIGIBILITY_ASSESSMENT,
        CaseStatus.SERVICE_AGREEMENT, CaseStatus.DOCUMENTS_COLLECTED,
        CaseStatus.CASE_PREPARATION, CaseStatus.COMPLAINT_SUBMITTED,
        CaseStatus.AUTHORITY_RESPONSE_PENDING, CaseStatus.FOLLOW_UP,
    ]
    resolved_statuses = [CaseStatus.SETTLED, CaseStatus.RECOVERED, CaseStatus.CLOSED]

    total_customers = tenant.customers.filter(is_active=True).count()
    total_cases = cases.count()
    open_cases = cases.filter(status__in=open_statuses).count()
    resolved_cases = cases.filter(status__in=resolved_statuses).count()
    escalated = cases.filter(is_escalated=True).count()
    stalled = cases.filter(is_stalled=True).count()
    new_enquiries_30d = cases.filter(created_at__gte=last_30).count()
    total_claimed = cases.aggregate(s=Sum('claimed_amount'))['s'] or Decimal('0')
    total_recovered = cases.aggregate(s=Sum('recovered_amount'))['s'] or Decimal('0')
    outstanding = cases.aggregate(s=Sum('outstanding_amount'))['s'] or Decimal('0')
    revenue = Invoice.objects.filter(tenant=tenant, status=InvoiceStatus.PAID).aggregate(
        s=Sum('total_amount'))['s'] or Decimal('0')
    outstanding_invoices = Invoice.objects.filter(
        tenant=tenant,
        status__in=[InvoiceStatus.ISSUED, InvoiceStatus.PARTIAL, InvoiceStatus.OVERDUE],
    ).aggregate(s=Sum('amount_due'))['s'] or Decimal('0')

    # Service-wise breakdown
    service_breakdown = (
        cases.values('service_category__name')
             .annotate(count=Count('id'), recovered=Sum('recovered_amount'))
             .order_by('-count')
    )

    return Response({
        'tenant': tenant.name,
        'snapshot_date': today.isoformat(),
        'total_customers': total_customers,
        'total_cases': total_cases,
        'open_cases': open_cases,
        'resolved_cases': resolved_cases,
        'escalated_cases': escalated,
        'stalled_cases': stalled,
        'new_enquiries_30d': new_enquiries_30d,
        'total_claimed_amount': str(total_claimed),
        'total_recovered_amount': str(total_recovered),
        'outstanding_amount': str(outstanding),
        'service_revenue': str(revenue),
        'outstanding_invoices': str(outstanding_invoices),
        'recovery_rate': str((total_recovered / total_claimed * 100).quantize(Decimal('0.01')) if total_claimed else 0),
        'service_breakdown': list(service_breakdown),
    })


class DashboardSnapshotViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DashboardSnapshotSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = DashboardSnapshot.objects.all()
    filterset_fields = ['tenant']

    def get_queryset(self):
        tenant = get_current_tenant()
        return self.queryset.filter(tenant=tenant) if tenant else self.queryset.none()
