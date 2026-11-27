from django.contrib import admin
from .models import PropertyClaimDetail


@admin.register(PropertyClaimDetail)
class PropertyClaimDetailAdmin(admin.ModelAdmin):
    list_display = ('case', 'claim_type', 'builder_name', 'project_name',
                    'property_value', 'resolution_status')
    list_filter = ('claim_type', 'resolution_status')
