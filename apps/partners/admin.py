from django.contrib import admin
from .models import Partner, PartnerReferral


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ('organisation_name', 'partner_type', 'contact_name', 'tenant', 'is_active')
    list_filter = ('is_active', 'partner_type', 'tenant')
    search_fields = ('organisation_name', 'contact_name', 'contact_phone')


@admin.register(PartnerReferral)
class PartnerReferralAdmin(admin.ModelAdmin):
    list_display = ('partner', 'customer', 'case', 'referral_code', 'commission_amount', 'commission_paid')
    list_filter = ('commission_paid',)
