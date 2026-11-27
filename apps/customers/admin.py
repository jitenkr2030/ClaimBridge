"""Customers admin."""
from django.contrib import admin
from .models import Customer, CustomerConsent, CustomerBankAccount, CustomerFeedback, CaseManagerRating


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'tenant', 'kyc_status', 'total_claims_count',
                    'total_recovered_amount', 'assigned_case_manager', 'is_active')
    list_filter = ('kyc_status', 'is_active', 'tenant', 'state', 'preferred_branch')
    search_fields = ('full_name', 'phone', 'email', 'pan_number', 'aadhaar_last4')
    readonly_fields = ('total_claims_count', 'total_claim_amount', 'total_recovered_amount',
                        'outstanding_amount', 'kyc_verified_at', 'created_at', 'updated_at')


@admin.register(CustomerConsent)
class CustomerConsentAdmin(admin.ModelAdmin):
    list_display = ('customer', 'consent_type', 'version', 'consented_at', 'withdrawn_at')
    list_filter = ('consent_type', 'version')
    search_fields = ('customer__full_name', 'customer__phone')


@admin.register(CustomerBankAccount)
class CustomerBankAccountAdmin(admin.ModelAdmin):
    list_display = ('customer', 'bank_name', 'account_number_masked', 'ifsc',
                    'is_lien_marked', 'is_frozen', 'is_primary')
    list_filter = ('is_lien_marked', 'is_frozen', 'is_primary')
    search_fields = ('customer__full_name', 'bank_name', 'ifsc')
    readonly_fields = ('account_number_enc',)


@admin.register(CustomerFeedback)
class CustomerFeedbackAdmin(admin.ModelAdmin):
    list_display = ('customer', 'case', 'feedback_type', 'rating', 'is_escalated',
                    'is_resolved', 'created_at')
    list_filter = ('feedback_type', 'is_escalated', 'is_resolved', 'consent_to_publish')
    search_fields = ('subject', 'body')


@admin.register(CaseManagerRating)
class CaseManagerRatingAdmin(admin.ModelAdmin):
    list_display = ('case_manager', 'case', 'overall_rating', 'communication_rating',
                    'responsiveness_rating', 'professionalism_rating', 'created_at')
    list_filter = ('overall_rating',)
