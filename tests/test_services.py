"""Tests for services catalog (10 divisions)."""
import pytest
from apps.services.models import ServiceCategory, ServiceSubcategory, DIVISIONS_SEED


@pytest.mark.django_db
class TestServiceCatalog:
    def test_seed_creates_10_categories(self, seed_data):
        count = ServiceCategory.objects.count()
        assert count == 10

    def test_division_numbers_unique(self, seed_data):
        nums = [c.division_number for c in ServiceCategory.objects.all()]
        assert len(set(nums)) == 10

    def test_flagship_divisions(self, seed_data):
        flagship = ServiceCategory.objects.filter(is_flagship=True)
        # Labour + Bank Lien should be flagship
        slugs = [f.slug for f in flagship]
        assert 'labour-recovery' in slugs
        assert 'bank-lien-freeze' in slugs

    def test_app_name_matches_django_app(self, seed_data):
        for cat in ServiceCategory.objects.all():
            assert cat.app_name in [
                'labour_claims', 'bank_lien', 'banking_disputes',
                'consumer_claims', 'insurance_claims', 'loan_disputes',
                'pension_claims', 'property_claims', 'cybercrime', 'other_claims',
            ]

    def test_get_by_app(self, seed_data):
        cat = ServiceCategory.get_by_app('labour_claims')
        assert cat is not None
        assert cat.division_number == 1

    def test_priority_1_categories(self, seed_data):
        p1 = ServiceCategory.objects.filter(priority=1)
        assert p1.count() == 2  # Labour + Bank Lien
