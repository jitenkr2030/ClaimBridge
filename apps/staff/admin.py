"""Staff admin."""
from django.contrib import admin
from .models import Branch, Employee, WorkloadSnapshot


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'tenant', 'city', 'manager', 'is_active')
    list_filter = ('is_active', 'tenant', 'state')
    search_fields = ('name', 'code', 'city')


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('employee_code', 'user', 'tenant', 'branch', 'designation', 'is_active')
    list_filter = ('is_active', 'tenant', 'branch', 'department')
    search_fields = ('employee_code', 'user__phone', 'user__first_name')


@admin.register(WorkloadSnapshot)
class WorkloadSnapshotAdmin(admin.ModelAdmin):
    list_display = ('employee', 'snapshot_date', 'active_cases', 'overdue_tasks', 'customer_satisfaction_score')
    list_filter = ('snapshot_date',)
