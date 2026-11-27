from django.contrib import admin
from .models import RecoveryTransaction, Settlement


@admin.register(RecoveryTransaction)
class RecoveryTransactionAdmin(admin.ModelAdmin):
    list_display = ('case', 'customer', 'amount', 'recovery_date', 'method',
                    'is_partial', 'verified_by', 'verified_at')
    list_filter = ('method', 'is_partial', 'tenant')
    search_fields = ('case__case_id', 'customer__full_name', 'reference_number')


@admin.register(Settlement)
class SettlementAdmin(admin.ModelAdmin):
    list_display = ('case', 'settlement_amount', 'settlement_date', 'is_via_escrow', 'is_active')
    list_filter = ('is_via_escrow', 'is_active')
