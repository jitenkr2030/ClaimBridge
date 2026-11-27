from django.contrib import admin
from .models import Advocate, AdvocateClientAuthorisation


@admin.register(Advocate)
class AdvocateAdmin(admin.ModelAdmin):
    list_display = ('user', 'bar_enrolment_number', 'bar_council_state',
                    'bar_verification_status', 'is_accepting_cases', 'is_active')
    list_filter = ('bar_verification_status', 'is_active', 'is_accepting_cases', 'primary_specialisation')
    search_fields = ('bar_enrolment_number', 'user__phone', 'user__first_name')


@admin.register(AdvocateClientAuthorisation)
class AdvocateClientAuthorisationAdmin(admin.ModelAdmin):
    list_display = ('advocate', 'customer', 'case', 'authorisation_type', 'signed_at', 'is_active')
    list_filter = ('authorisation_type', 'is_active')
