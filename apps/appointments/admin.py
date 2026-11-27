from django.contrib import admin
from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'case', 'appointment_type', 'scheduled_at',
                    'is_completed', 'completed_at')
    list_filter = ('appointment_type', 'is_completed', 'tenant')
    search_fields = ('title', 'case__case_id', 'location', 'authority')
