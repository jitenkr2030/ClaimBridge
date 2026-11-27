"""Tenants admin."""
from django.contrib import admin
from .models import Tenant, TenantMembership


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'plan', 'status', 'is_internal', 'created_at')
    list_filter = ('status', 'plan', 'is_internal')
    search_fields = ('name', 'legal_name', 'slug', 'gst_number')
    filter_horizontal = ('service_categories',)
    readonly_fields = ('created_at', 'updated_at')


@admin.register(TenantMembership)
class TenantMembershipAdmin(admin.ModelAdmin):
    list_display = ('tenant', 'user', 'role_override', 'is_default', 'status', 'joined_at')
    list_filter = ('status', 'is_default')
    search_fields = ('tenant__name', 'user__phone')
