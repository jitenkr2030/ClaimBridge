"""Services admin."""
from django.contrib import admin
from .models import ServiceCategory, ServiceSubcategory, ServicePackage


@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ('division_number', 'name', 'app_name', 'priority', 'is_flagship', 'is_active')
    list_filter = ('priority', 'is_active', 'is_flagship')
    search_fields = ('name', 'slug', 'app_name')
    ordering = ['division_number']


@admin.register(ServiceSubcategory)
class ServiceSubcategoryAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'category', 'estimated_days', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('name', 'code', 'slug')


@admin.register(ServicePackage)
class ServicePackageAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'fee_model', 'base_fee', 'gst_applicable', 'is_active')
    list_filter = ('fee_model', 'is_active')
    search_fields = ('name', 'slug')
