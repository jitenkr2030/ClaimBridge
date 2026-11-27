from django.contrib import admin
from .models import BankLienCaseDetail, LienTransaction, IssuingAuthority


class LienTransactionInline(admin.TabularInline):
    model = LienTransaction
    extra = 0
    fields = ('transaction_date', 'amount', 'direction', 'counterparty_name',
              'utr_rrn', 'channel', 'is_explained', 'is_suspicious')


@admin.register(BankLienCaseDetail)
class BankLienCaseDetailAdmin(admin.ModelAdmin):
    list_display = ('case', 'restriction_type', 'restriction_amount',
                    'available_balance_after_restriction', 'issuing_authority_type',
                    'investigation_status', 'is_full_restoration')
    list_filter = ('restriction_type', 'investigation_status', 'issuing_authority_type',
                   'is_full_restoration')
    search_fields = ('case__case_id', 'bank_reference_number', 'ncrp_complaint_reference',
                     'issuing_authority_name')
    inlines = [LienTransactionInline]
    readonly_fields = ('available_balance_after_restriction', 'created_at', 'updated_at')


@admin.register(IssuingAuthority)
class IssuingAuthorityAdmin(admin.ModelAdmin):
    list_display = ('name', 'authority_type', 'state', 'city', 'is_active')
    list_filter = ('authority_type', 'state', 'is_active')
