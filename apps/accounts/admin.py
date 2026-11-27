"""Admin for accounts."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from .models import User, OtpCode


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ('phone', 'full_name', 'role', 'tenant', 'branch', 'phone_verified', 'is_active')
    list_filter = ('role', 'is_active', 'phone_verified', 'tenant', 'branch')
    search_fields = ('phone', 'first_name', 'last_name', 'email')
    ordering = ('-date_joined',)
    fieldsets = (
        (None, {'fields': ('phone', 'password')}),
        ('Personal', {'fields': ('first_name', 'last_name', 'email', 'avatar', 'preferred_language')}),
        ('Role & Tenant', {'fields': ('role', 'tenant', 'branch', 'employee')}),
        ('Verification', {'fields': ('phone_verified', 'email_verified', 'mfa_enabled', 'mfa_secret')}),
        ('Consent (DPDP)', {'fields': ('privacy_consent_version', 'privacy_consent_at', 'marketing_consent')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Dates', {'fields': ('last_login', 'last_active_at', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('phone', 'role', 'tenant', 'branch', 'is_active', 'is_staff'),
        }),
    )
    readonly_fields = ('date_joined', 'last_login', 'last_active_at')


@admin.register(OtpCode)
class OtpCodeAdmin(admin.ModelAdmin):
    list_display = ('phone', 'purpose', 'verified', 'attempts', 'created_at', 'expires_at')
    list_filter = ('purpose', 'verified', 'tenant')
    search_fields = ('phone',)
    readonly_fields = ('code', 'created_at', 'consumed_at', 'ip_address', 'user_agent')
    ordering = ('-created_at',)
