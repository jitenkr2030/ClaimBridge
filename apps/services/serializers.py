"""Service serializers + API."""
from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from apps.accounts.permissions import IsSuperAdmin
from apps.tenants.middleware import get_current_tenant
from .models import ServiceCategory, ServiceSubcategory, ServicePackage


class ServiceSubcategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceSubcategory
        fields = [
            'id', 'category', 'name', 'slug', 'code', 'description',
            'relevant_authorities', 'estimated_days',
            'typical_claim_amount_range', 'required_documents',
            'required_information', 'is_active',
        ]


class ServiceCategorySerializer(serializers.ModelSerializer):
    subcategories = ServiceSubcategorySerializer(many=True, read_only=True)

    class Meta:
        model = ServiceCategory
        fields = [
            'id', 'name', 'slug', 'division_number', 'description',
            'app_name', 'icon', 'color', 'priority', 'is_flagship', 'is_active',
            'default_fixed_fee', 'default_consultation_fee', 'default_milestone_fee',
            'subcategories',
        ]


class ServicePackageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServicePackage
        fields = [
            'id', 'category', 'name', 'slug', 'description', 'fee_model',
            'base_fee', 'milestone_count', 'milestone_amounts',
            'gst_applicable', 'is_active',
        ]


class ServiceCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """List all service divisions available to the current tenant."""
    serializer_class = ServiceCategorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        tenant = get_current_tenant()
        qs = ServiceCategory.objects.filter(is_active=True)
        if tenant and not tenant.is_internal:
            qs = qs.filter(tenants=tenant)
        return qs


class ServiceSubcategoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ServiceSubcategorySerializer
    permission_classes = [IsAuthenticated]
    queryset = ServiceSubcategory.objects.filter(is_active=True)
    filterset_fields = ['category', 'is_active']


class ServicePackageViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ServicePackageSerializer
    permission_classes = [IsAuthenticated]
    queryset = ServicePackage.objects.filter(is_active=True)
    filterset_fields = ['category', 'fee_model']
