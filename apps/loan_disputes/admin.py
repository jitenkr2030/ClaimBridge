from django.contrib import admin
from .models import LoanDisputeDetail


@admin.register(LoanDisputeDetail)
class LoanDisputeDetailAdmin(admin.ModelAdmin):
    list_display = ('case', 'dispute_type', 'lender_name', 'lender_type',
                    'outstanding_claimed', 'resolution_status')
    list_filter = ('dispute_type', 'lender_type', 'resolution_status')
