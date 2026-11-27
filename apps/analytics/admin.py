from django.contrib import admin
from .models import DashboardSnapshot


@admin.register(DashboardSnapshot)
class DashboardSnapshotAdmin(admin.ModelAdmin):
    list_display = ('tenant', 'snapshot_date', 'total_customers', 'registered_cases',
                    'total_recovered_amount', 'total_service_revenue')
    list_filter = ('tenant', 'snapshot_date')
