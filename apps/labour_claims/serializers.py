"""Labour Claims API — calculations + case detail extension."""
from decimal import Decimal
from datetime import date
from rest_framework import serializers, viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from dataclasses import asdict
from apps.accounts.permissions import IsOwnerOrStaff, IsStaff
from apps.tenants.middleware import get_current_tenant
from .models import EmploymentDetails, LabourCaseDetail, CalculationRecord
from . import calculators


class EmploymentDetailsSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    class Meta:
        model = EmploymentDetails
        fields = '__all__'
        read_only_fields = ['created_at']


class LabourCaseDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = LabourCaseDetail
        fields = '__all__'
        read_only_fields = ['created_at', 'computed_amount']


class CalculationRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = CalculationRecord
        fields = '__all__'
        read_only_fields = ['created_at', 'created_by']


class EmploymentDetailsViewSet(viewsets.ModelViewSet):
    serializer_class = EmploymentDetailsSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    owner_field = 'customer'
    queryset = EmploymentDetails.objects.all()
    filterset_fields = ['customer', 'is_currently_employed']

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(customer__user=user)
        tenant = get_current_tenant()
        return self.queryset.filter(customer__tenant=tenant) if tenant else self.queryset.none()


class LabourCaseDetailViewSet(viewsets.ModelViewSet):
    serializer_class = LabourCaseDetailSerializer
    permission_classes = [IsAuthenticated]
    queryset = LabourCaseDetail.objects.all()
    filterset_fields = ['labour_case_type', 'filed_with_labour_dept', 'advocate_engaged']

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(case__customer__user=user)
        tenant = get_current_tenant()
        if tenant:
            return self.queryset.filter(case__tenant=tenant)
        return self.queryset.none()


class CalculationRecordViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CalculationRecordSerializer
    permission_classes = [IsAuthenticated]
    queryset = CalculationRecord.objects.all()
    filterset_fields = ['case', 'calc_type']

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(case__customer__user=user)
        tenant = get_current_tenant()
        return self.queryset.filter(case__tenant=tenant) if tenant else self.queryset.none()


# ---------------------------------------------------------------------------
# Calculator endpoints
# ---------------------------------------------------------------------------
class SalaryArrearsCalcView(APIView):
    """POST /api/labour/calc/salary-arrears"""
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        try:
            inp = calculators.SalaryArrearsInput(
                monthly_salary=Decimal(str(request.data.get('monthly_salary', 0))),
                unpaid_period_start=date.fromisoformat(request.data['unpaid_period_start']),
                unpaid_period_end=date.fromisoformat(request.data['unpaid_period_end']),
                daily_wage=Decimal(str(request.data.get('daily_wage', 0) or 0)),
            )
            res = calculators.compute_salary_arrears(inp)
            return Response(asdict(res))
        except (KeyError, ValueError) as e:
            return Response({'detail': str(e)}, status=400)


class OvertimeCalcView(APIView):
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        try:
            inp = calculators.OvertimeInput(
                normal_rate_per_hour=Decimal(str(request.data['normal_rate_per_hour'])),
                overtime_hours=Decimal(str(request.data['overtime_hours'])),
                multiplier=Decimal(str(request.data.get('multiplier', '2.0'))),
            )
            res = calculators.compute_overtime_pay(inp)
            return Response(asdict(res))
        except (KeyError, ValueError) as e:
            return Response({'detail': str(e)}, status=400)


class GratuityCalcView(APIView):
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        try:
            inp = calculators.GratuityInput(
                last_drawn_basic_plus_da=Decimal(str(request.data['last_drawn_basic_plus_da'])),
                years_of_service=Decimal(str(request.data['years_of_service'])),
                is_covered_organisation=request.data.get('is_covered_organisation', True),
            )
            res = calculators.compute_gratuity(inp)
            return Response(asdict(res))
        except (KeyError, ValueError) as e:
            return Response({'detail': str(e)}, status=400)


class LeaveEncashmentCalcView(APIView):
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        try:
            inp = calculators.LeaveEncashmentInput(
                monthly_basic=Decimal(str(request.data['monthly_basic'])),
                earned_leave_balance=Decimal(str(request.data['earned_leave_balance'])),
                is_govt_employee=request.data.get('is_govt_employee', False),
            )
            res = calculators.compute_leave_encashment(inp)
            return Response(asdict(res))
        except (KeyError, ValueError) as e:
            return Response({'detail': str(e)}, status=400)


class FullFinalCalcView(APIView):
    permission_classes = [IsAuthenticated, IsStaff]
    def post(self, request):
        try:
            inp = calculators.FullFinalInput(
                salary_arrears=Decimal(str(request.data.get('salary_arrears', 0))),
                overtime_pay=Decimal(str(request.data.get('overtime_pay', 0))),
                gratuity=Decimal(str(request.data.get('gratuity', 0))),
                leave_encashment=Decimal(str(request.data.get('leave_encashment', 0))),
                bonus_payable=Decimal(str(request.data.get('bonus_payable', 0))),
                notice_period_payable=Decimal(str(request.data.get('notice_period_payable', 0))),
                reimbursements_pending=Decimal(str(request.data.get('reimbursements_pending', 0))),
                deductions_authorised=Decimal(str(request.data.get('deductions_authorised', 0))),
                deductions_disputed=Decimal(str(request.data.get('deductions_disputed', 0) or 0)),
            )
            res = calculators.compute_full_final_settlement(inp)
            # asdict doesn't serialise dicts well, so manually convert
            data = {
                'gross_payable': str(res.gross_payable),
                'total_deductions': str(res.total_deductions),
                'net_payable': str(res.net_payable),
                'components': res.components,
                'formula_used': res.formula_used,
                'legal_basis': res.legal_basis,
            }
            return Response(data)
        except (KeyError, ValueError) as e:
            return Response({'detail': str(e)}, status=400)
