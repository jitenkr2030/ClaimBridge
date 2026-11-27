from django.contrib import admin
from .models import BankingDisputeDetail


@admin.register(BankingDisputeDetail)
class BankingDisputeDetailAdmin(admin.ModelAdmin):
    list_display = ('case', 'dispute_type', 'disputed_amount', 'resolution_status',
                    'bank_complaint_reference', 'rbi_cms_reference')
    list_filter = ('dispute_type', 'resolution_status')
