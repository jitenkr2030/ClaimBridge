from django.contrib import admin
from .models import InsuranceClaimDetail


@admin.register(InsuranceClaimDetail)
class InsuranceClaimDetailAdmin(admin.ModelAdmin):
    list_display = ('case', 'insurance_type', 'insurer_name', 'policy_number',
                    'claim_amount', 'resolution_status')
    list_filter = ('insurance_type', 'resolution_status')
