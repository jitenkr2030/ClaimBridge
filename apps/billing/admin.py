from django.contrib import admin
from .models import Invoice


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'customer', 'invoice_type', 'status',
                    'total_amount', 'amount_due', 'issued_at', 'paid_at')
    list_filter = ('status', 'invoice_type', 'tenant')
    search_fields = ('invoice_number', 'customer__full_name', 'case__case_id')
    readonly_fields = ('invoice_number', 'gst_amount', 'total_amount',
                       'amount_paid', 'amount_due', 'issued_at', 'paid_at',
                       'cancelled_at', 'created_at', 'updated_at')
