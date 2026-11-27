"""Tests for OTP-based authentication API flow."""
import pytest
from rest_framework.test import APIClient
from apps.accounts.models import User, OtpCode, Role
from apps.tenants.models import Tenant


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
class TestOtpFlow:
    def test_request_otp(self, api_client, tenant):
        # Override middleware to set tenant
        response = api_client.post(
            '/api/auth/otp/request',
            {'phone': '+919876543210', 'purpose': 'login'},
            format='json',
            HTTP_X_TENANT_SLUG=tenant.slug,
        )
        assert response.status_code == 200
        data = response.data
        assert 'expires_in' in data
        # In DEBUG, returns debug_code
        if 'debug_code' in data:
            otp = OtpCode.objects.filter(phone='+919876543210').order_by('-created_at').first()
            assert otp.code == data['debug_code']

    def test_verify_otp_new_user_returns_onboarding_required(self, api_client, tenant):
        # Request OTP
        api_client.post(
            '/api/auth/otp/request',
            {'phone': '+919876543299', 'purpose': 'login'},
            format='json',
            HTTP_X_TENANT_SLUG=tenant.slug,
        )
        otp = OtpCode.objects.filter(phone='+919876543299').order_by('-created_at').first()
        # Verify
        response = api_client.post(
            '/api/auth/otp/verify',
            {'phone': '+919876543299', 'code': otp.code, 'purpose': 'login'},
            format='json',
            HTTP_X_TENANT_SLUG=tenant.slug,
        )
        assert response.status_code == 200
        data = response.data
        assert data.get('verified') is True
        assert data.get('requires_onboarding') is True

    def test_verify_otp_existing_user_returns_jwt(self, api_client, tenant, customer_user):
        # Customer user exists with phone +919999900001
        api_client.post(
            '/api/auth/otp/request',
            {'phone': '+919999900001', 'purpose': 'login'},
            format='json',
            HTTP_X_TENANT_SLUG=tenant.slug,
        )
        otp = OtpCode.objects.filter(phone='+919999900001').order_by('-created_at').first()
        response = api_client.post(
            '/api/auth/otp/verify',
            {'phone': '+919999900001', 'code': otp.code, 'purpose': 'login'},
            format='json',
            HTTP_X_TENANT_SLUG=tenant.slug,
        )
        assert response.status_code == 200
        data = response.data
        assert 'access' in data
        assert 'refresh' in data
        assert data['user']['phone'] == '+919999900001'

    def test_verify_wrong_otp(self, api_client, tenant):
        api_client.post(
            '/api/auth/otp/request',
            {'phone': '+919876543211', 'purpose': 'login'},
            format='json',
            HTTP_X_TENANT_SLUG=tenant.slug,
        )
        response = api_client.post(
            '/api/auth/otp/verify',
            {'phone': '+919876543211', 'code': '000000', 'purpose': 'login'},
            format='json',
            HTTP_X_TENANT_SLUG=tenant.slug,
        )
        assert response.status_code == 400


@pytest.mark.django_db
class TestCustomerOnboarding:
    def test_onboard_after_otp(self, api_client, tenant):
        # Step 1: request OTP
        api_client.post(
            '/api/auth/otp/request',
            {'phone': '+919876543298', 'purpose': 'login'},
            format='json',
            HTTP_X_TENANT_SLUG=tenant.slug,
        )
        # Step 2: verify OTP
        otp = OtpCode.objects.filter(phone='+919876543298').order_by('-created_at').first()
        api_client.post(
            '/api/auth/otp/verify',
            {'phone': '+919876543298', 'code': otp.code, 'purpose': 'login'},
            format='json',
            HTTP_X_TENANT_SLUG=tenant.slug,
        )
        # Step 3: onboard
        response = api_client.post(
            '/api/auth/onboard',
            {'phone': '+919876543298', 'first_name': 'Rahul', 'last_name': 'Test',
             'email': 'rahul@test.com', 'preferred_language': 'en'},
            format='json',
            HTTP_X_TENANT_SLUG=tenant.slug,
        )
        assert response.status_code == 201
        assert 'access' in response.data
        # User + Customer profile created
        user = User.objects.get(phone='+919876543298')
        assert user.role == Role.CUSTOMER
        assert user.phone_verified
        assert hasattr(user, 'customer_profile')
