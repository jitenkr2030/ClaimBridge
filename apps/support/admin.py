from django.contrib import admin
from .models import CallbackRequest, SupportTicket, FaqArticle


@admin.register(CallbackRequest)
class CallbackRequestAdmin(admin.ModelAdmin):
    list_display = ('customer_name', 'phone', 'preferred_time', 'is_scheduled', 'handled_by', 'created_at')
    list_filter = ('is_scheduled', 'tenant')


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ('subject', 'customer', 'status', 'priority', 'assigned_to', 'created_at')
    list_filter = ('status', 'priority', 'tenant')


@admin.register(FaqArticle)
class FaqArticleAdmin(admin.ModelAdmin):
    list_display = ('question', 'category', 'is_published', 'views')
    list_filter = ('category', 'is_published')
