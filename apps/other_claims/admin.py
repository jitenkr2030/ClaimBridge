from django.contrib import admin
from .models import OtherClaimDetail


@admin.register(OtherClaimDetail)
class OtherClaimDetailAdmin(admin.ModelAdmin):
    list_display = ('case', 'claim_type', 'authority_name', 'claimed_amount',
                    'cpgrams_reference', 'resolution_status')
    list_filter = ('claim_type', 'resolution_status')
