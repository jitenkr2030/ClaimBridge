"""
Staff app — Branch + Employee + internal roles.

An Employee is an internal staff member (case manager, investigation officer,
etc.) belonging to a Branch under a Tenant. The User model links via FK
(user.employee). Each Employee has workload stats.
"""
from django.db import models
from django.utils import timezone


class Branch(models.Model):
    """Physical branch of the organisation under a Tenant."""
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.PROTECT, related_name='branches')
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=20)
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=80)
    state = models.CharField(max_length=80)
    pincode = models.CharField(max_length=10)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    manager = models.ForeignKey('Employee', on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='managed_branches')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'staff_branch'
        ordering = ['name']
        unique_together = [('tenant', 'code')]
        indexes = [models.Index(fields=['tenant', 'is_active'])]

    def __str__(self):
        return f'{self.name} ({self.code})'


class Employee(models.Model):
    """Internal staff member."""
    user = models.OneToOneField('accounts.User', on_delete=models.CASCADE, related_name='employee_profile')
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.PROTECT, related_name='employees')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='employees')
    employee_code = models.CharField(max_length=20, db_index=True)
    designation = models.CharField(max_length=80)
    department = models.CharField(max_length=80, blank=True)
    date_of_joining = models.DateField()
    date_of_leaving = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    # Workload stats
    active_cases_count = models.PositiveIntegerField(default=0)
    resolved_cases_count = models.PositiveIntegerField(default=0)
    avg_resolution_days = models.DecimalField(max_digits=6, decimal_places=2, default=0)

    # Skills / scope
    specialisations = models.JSONField(default=list, blank=True,
        help_text='List of service_category slugs this employee handles')
    languages = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'staff_employee'
        ordering = ['employee_code']
        unique_together = [('tenant', 'employee_code')]
        indexes = [
            models.Index(fields=['tenant', 'is_active']),
            models.Index(fields=['branch', 'is_active']),
        ]

    def __str__(self):
        return f'{self.user.full_name} ({self.employee_code})'

    @property
    def display_name(self):
        return self.user.full_name


class WorkloadSnapshot(models.Model):
    """Daily snapshot of employee workload — for analytics and rebalancing."""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='workload_snapshots')
    snapshot_date = models.DateField()
    active_cases = models.PositiveIntegerField(default=0)
    overdue_tasks = models.PositiveIntegerField(default=0)
    pending_followups = models.PositiveIntegerField(default=0)
    avg_first_response_hours = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    customer_satisfaction_score = models.DecimalField(max_digits=4, decimal_places=2, default=0)

    class Meta:
        db_table = 'staff_workload_snapshot'
        ordering = ['-snapshot_date']
        unique_together = [('employee', 'snapshot_date')]
