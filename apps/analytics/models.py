"""Analytics app — Dashboard stats + KPIs."""
from django.db import models
from django.utils import timezone


class DashboardSnapshot(models.Model):
    """Daily tenant dashboard snapshot — precomputed for fast rendering."""
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, related_name='dashboard_snapshots')
    snapshot_date = models.DateField(db_index=True)
    total_customers = models.PositiveIntegerField(default=0)
    new_enquiries = models.PositiveIntegerField(default=0)
    registered_cases = models.PositiveIntegerField(default=0)
    cases_in_progress = models.PositiveIntegerField(default=0)
    cases_awaiting_authority = models.PositiveIntegerField(default=0)
    cases_resolved = models.PositiveIntegerField(default=0)
    cases_closed = models.PositiveIntegerField(default=0)
    cases_escalated = models.PositiveIntegerField(default=0)
    total_claimed_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_recovered_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_service_revenue = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    outstanding_payments = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    avg_resolution_days = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    customer_satisfaction = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    service_breakdown = models.JSONField(default=dict)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'analytics_dashboard_snapshot'
        ordering = ['-snapshot_date']
        unique_together = [('tenant', 'snapshot_date')]
