from django.contrib import admin
from .models import PensionClaimDetail


@admin.register(PensionClaimDetail)
class PensionClaimDetailAdmin(admin.ModelAdmin):
    list_display = ('case', 'claim_type', 'employer_name', 'uan', 'claimed_amount',
                    'resolution_status')
    list_filter = ('claim_type', 'resolution_status')
