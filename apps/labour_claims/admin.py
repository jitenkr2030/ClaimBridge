from django.contrib import admin
from .models import EmploymentDetails, LabourCaseDetail, CalculationRecord


@admin.register(EmploymentDetails)
class EmploymentDetailsAdmin(admin.ModelAdmin):
    list_display = ('customer', 'employer_name', 'designation', 'employment_type',
                    'date_of_joining', 'date_of_leaving', 'is_currently_employed')
    list_filter = ('employment_type', 'is_currently_employed', 'employer_state')
    search_fields = ('customer__full_name', 'employer_name', 'employee_id')


@admin.register(LabourCaseDetail)
class LabourCaseDetailAdmin(admin.ModelAdmin):
    list_display = ('case', 'labour_case_type', 'claimed_amount', 'computed_amount',
                    'filed_with_labour_dept', 'advocate_engaged', 'court_case_filed')
    list_filter = ('labour_case_type', 'filed_with_labour_dept', 'advocate_engaged')
    search_fields = ('case__case_id', 'samadhan_reference', 'court_case_number')


@admin.register(CalculationRecord)
class CalculationRecordAdmin(admin.ModelAdmin):
    list_display = ('case', 'calc_type', 'computed_amount', 'legal_basis', 'created_at')
    list_filter = ('calc_type',)
