from django.contrib import admin
from .models import (
    Case, CaseActivity, CaseTask, CaseCommunication,
    CaseIntakeChecklist, CaseComment, CaseTransfer, CaseClosureReport,
)


class CaseActivityInline(admin.TabularInline):
    model = CaseActivity
    extra = 0
    readonly_fields = ('actor', 'action', 'description', 'metadata', 'created_at')


@admin.register(Case)
class CaseAdmin(admin.ModelAdmin):
    list_display = ('case_id', 'customer', 'service_category', 'status', 'priority',
                    'claimed_amount', 'recovered_amount', 'assigned_case_manager', 'branch')
    list_filter = ('status', 'priority', 'service_category', 'branch', 'is_escalated', 'tenant')
    search_fields = ('case_id', 'title', 'customer__full_name', 'customer__phone', 'institution')
    readonly_fields = ('claimed_amount', 'verified_amount', 'disputed_amount',
                       'settled_amount', 'recovered_amount', 'outstanding_amount',
                       'registered_at', 'accepted_at', 'submitted_at', 'resolved_at',
                       'closed_at', 'is_stalled', 'ai_risk_score', 'ai_priority_score',
                       'created_at', 'updated_at', 'case_id')
    inlines = [CaseActivityInline]


@admin.register(CaseTask)
class CaseTaskAdmin(admin.ModelAdmin):
    list_display = ('case', 'assigned_to', 'title', 'due_at', 'completed_at', 'is_overdue')
    list_filter = ('is_overdue', 'is_escalated', 'priority')


@admin.register(CaseCommunication)
class CaseCommunicationAdmin(admin.ModelAdmin):
    list_display = ('case', 'channel', 'direction', 'counterparty', 'handled_by', 'created_at')
    list_filter = ('channel', 'direction')


@admin.register(CaseIntakeChecklist)
class CaseIntakeChecklistAdmin(admin.ModelAdmin):
    list_display = ('case', 'completion_percentage', 'completed_by', 'completed_at')
    readonly_fields = ('completion_percentage',)


@admin.register(CaseComment)
class CaseCommentAdmin(admin.ModelAdmin):
    list_display = ('case', 'author', 'is_customer_visible', 'is_pinned', 'created_at')
    list_filter = ('is_customer_visible', 'is_pinned')
    search_fields = ('body',)


@admin.register(CaseTransfer)
class CaseTransferAdmin(admin.ModelAdmin):
    list_display = ('case', 'from_employee', 'to_employee', 'transfer_type', 'status', 'created_at')
    list_filter = ('status', 'transfer_type')


@admin.register(CaseClosureReport)
class CaseClosureReportAdmin(admin.ModelAdmin):
    list_display = ('case', 'closure_type', 'recovered_amount_final',
                    'customer_satisfaction_score', 'approved_at', 'closed_at')
    list_filter = ('closure_type',)
