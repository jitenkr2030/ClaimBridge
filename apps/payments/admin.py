from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('payment_id', 'customer', 'amount', 'status', 'payment_method',
                    'cashfree_order_id', 'initiated_at', 'completed_at')
    list_filter = ('status', 'payment_method', 'tenant')
    search_fields = ('payment_id', 'cashfree_order_id', 'cashfree_payment_id',
                     'customer__full_name', 'invoice__invoice_number')
    readonly_fields = ('payment_id', 'cashfree_order_id', 'cashfree_payment_id',
                       'payment_details', 'initiated_at', 'completed_at', 'refunded_at',
                       'created_at', 'updated_at')
