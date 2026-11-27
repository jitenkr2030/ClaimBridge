from django.contrib import admin
from .models import CybercrimeCaseDetail


@admin.register(CybercrimeCaseDetail)
class CybercrimeCaseDetailAdmin(admin.ModelAdmin):
    list_display = ('case', 'case_subtype', 'fraud_amount', 'ncrp_reference',
                    'amount_recovered', 'resolution_status')
    list_filter = ('case_subtype', 'resolution_status', 'ncrp_complaint_filed')
