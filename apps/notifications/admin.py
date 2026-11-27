from django.contrib import admin
from .models import Notification, NotificationTemplate


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('channel', 'to', 'template_id', 'status', 'provider', 'attempts', 'created_at')
    list_filter = ('channel', 'status', 'provider', 'tenant')
    search_fields = ('to', 'template_id', 'case__case_id', 'customer__full_name')
    readonly_fields = ('provider_response', 'last_attempt_at', 'sent_at', 'delivered_at')


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    list_display = ('code', 'channel', 'name', 'dlt_template_id', 'active')
    list_filter = ('channel', 'active')
