from django.contrib import admin
from .models import AuditAction, DataSubjectRequest, DataBreachReport


@admin.register(AuditAction)
class AuditActionAdmin(admin.ModelAdmin):
    list_display = ('action', 'actor', 'target_type', 'target_id', 'tenant', 'created_at')
    list_filter = ('action', 'target_type', 'tenant')
    search_fields = ('action', 'description', 'target_id')


@admin.register(DataSubjectRequest)
class DataSubjectRequestAdmin(admin.ModelAdmin):
    list_display = ('customer', 'request_type', 'status', 'received_at', 'deadline_at', 'completed_at')
    list_filter = ('status', 'request_type')


@admin.register(DataBreachReport)
class DataBreachReportAdmin(admin.ModelAdmin):
    list_display = ('tenant', 'severity', 'breach_detected_at', 'affected_customers_count',
                    'dpb_notified_at', 'affected_customers_notified_at')
    list_filter = ('severity',)
