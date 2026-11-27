from django.contrib import admin
from .models import ConsumerClaimDetail


@admin.register(ConsumerClaimDetail)
class ConsumerClaimDetailAdmin(admin.ModelAdmin):
    list_display = ('case', 'claim_type', 'disputed_amount', 'seller_name',
                    'resolution_status', 'consumer_commission_ref')
    list_filter = ('claim_type', 'resolution_status')
