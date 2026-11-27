from django.contrib import admin
from .models import AgreementTemplate, ServiceAgreement, DigitalConsent


@admin.register(AgreementTemplate)
class AgreementTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'version', 'service_category', 'is_active', 'effective_from')
    list_filter = ('is_active', 'service_category')


@admin.register(ServiceAgreement)
class ServiceAgreementAdmin(admin.ModelAdmin):
    list_display = ('case', 'customer', 'status', 'fee_amount_agreed',
                    'customer_signed_at', 'approved_at')
    list_filter = ('status', 'fee_model')


@admin.register(DigitalConsent)
class DigitalConsentAdmin(admin.ModelAdmin):
    list_display = ('customer', 'consent_type', 'version', 'consented_at',
                    'withdrawn_at', 'is_active')
    list_filter = ('consent_type', 'version')
