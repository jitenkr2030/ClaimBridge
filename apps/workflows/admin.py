from django.contrib import admin
from .models import Workflow, WorkflowStep, CaseWorkflowInstance


@admin.register(Workflow)
class WorkflowAdmin(admin.ModelAdmin):
    list_display = ('name', 'service_category', 'tenant', 'is_default', 'version', 'is_active')
    list_filter = ('is_active', 'is_default', 'service_category')


@admin.register(WorkflowStep)
class WorkflowStepAdmin(admin.ModelAdmin):
    list_display = ('workflow', 'order', 'status', 'name', 'responsible_role', 'sla_hours')
    list_filter = ('workflow',)
    ordering = ['workflow', 'order']
