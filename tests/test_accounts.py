"""Tests for accounts app — User, OTP, JWT."""
import pytest
from django.test import TestCase
from apps.accounts.models import User, OtpCode, Role, OtpError


@pytest.mark.django_db
class TestUserModel:
    def test_create_user_with_phone(self):
        u = User.objects.create_user(phone='+919876543210')
        assert u.pk is not None
        assert u.role == Role.CUSTOMER
        assert u.phone_verified is False
        assert u.is_active is True

    def test_create_superuser(self):
        u = User.objects.create_superuser(phone='+919999999999', password='supersecret123')
        assert u.is_superuser
        assert u.is_staff
        assert u.role == Role.SUPER_ADMIN
        assert u.phone_verified is True

    def test_phone_unique(self):
        User.objects.create_user(phone='+919876543210')
        with pytest.raises(Exception):
            User.objects.create_user(phone='+919876543210')

    def test_role_properties(self):
        cust = User.objects.create_user(phone='+919876543211')
        assert cust.is_customer
        assert not cust.is_staff_role

        cm = User.objects.create_user(phone='+919876543212', role=Role.CASE_MANAGER)
        assert cm.is_staff_role
        assert not cm.is_customer


@pytest.mark.django_db
class TestOtpCode:
    def test_generate_code_length(self):
        from django.conf import settings
        code = OtpCode.generate_code()
        assert len(code) == settings.OTP_LENGTH
        assert code.isdigit()

    def test_request_otp_creates_record(self):
        otp = OtpCode.request_otp('+919876543210')
        assert otp.pk is not None
        assert otp.code.isdigit()
        assert otp.verified is False
        assert otp.attempts == 0

    def test_request_otp_cooldown(self):
        OtpCode.request_otp('+919876543210')
        with pytest.raises(OtpError):
            OtpCode.request_otp('+919876543210')

    def test_verify_success(self):
        otp = OtpCode.request_otp('+919876543210')
        result = otp.verify(otp.code)
        assert result is True
        assert otp.verified is True
        assert otp.consumed_at is not None

    def test_verify_wrong_code(self):
        otp = OtpCode.request_otp('+919876543210')
        result = otp.verify('000000')
        assert result is False
        assert otp.attempts == 1

    def test_verify_expired(self):
        from datetime import timedelta
        from django.utils import timezone
        otp = OtpCode.request_otp('+919876543210')
        otp.expires_at = timezone.now() - timedelta(minutes=10)
        otp.save()
        with pytest.raises(OtpError):
            otp.verify(otp.code)

    def test_verify_max_attempts(self):
        from django.conf import settings
        otp = OtpCode.request_otp('+919876543210')
        for _ in range(settings.OTP_RETRY_LIMIT):
            otp.verify('000000')
        with pytest.raises(OtpError):
            otp.verify('000000')
