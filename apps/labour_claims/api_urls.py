from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import (
    EmploymentDetailsViewSet, LabourCaseDetailViewSet, CalculationRecordViewSet,
    SalaryArrearsCalcView, OvertimeCalcView, GratuityCalcView,
    LeaveEncashmentCalcView, FullFinalCalcView,
)

app_name = 'labour_api'

router = DefaultRouter()
router.register('labour/employments', EmploymentDetailsViewSet, basename='labour-employment')
router.register('labour/case-details', LabourCaseDetailViewSet, basename='labour-case-detail')
router.register('labour/calculations', CalculationRecordViewSet, basename='labour-calc')

urlpatterns = [
    path('', include(router.urls)),
    path('labour/calc/salary-arrears', SalaryArrearsCalcView.as_view(), name='calc-salary-arrears'),
    path('labour/calc/overtime', OvertimeCalcView.as_view(), name='calc-overtime'),
    path('labour/calc/gratuity', GratuityCalcView.as_view(), name='calc-gratuity'),
    path('labour/calc/leave-encashment', LeaveEncashmentCalcView.as_view(), name='calc-leave-encashment'),
    path('labour/calc/full-final', FullFinalCalcView.as_view(), name='calc-full-final'),
]
