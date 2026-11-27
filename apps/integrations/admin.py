from django.contrib import admin
from .models import GovernmentAuthority, AuthoritySubmission


@admin.register(GovernmentAuthority)
class GovernmentAuthorityAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'jurisdiction', 'api_available', 'is_active')
    list_filter = ('category', 'jurisdiction', 'is_active', 'api_available')
    search_fields = ('name', 'short_name')


@admin.register(AuthoritySubmission)
class AuthoritySubmissionAdmin(admin.ModelAdmin):
    list_display = ('case', 'authority', 'submission_reference', 'submission_date',
                    'status', 'expected_response_date', 'actual_response_date')
    list_filter = ('status', 'submission_method', 'authority')
    search_fields = ('case__case_id', 'submission_reference')
