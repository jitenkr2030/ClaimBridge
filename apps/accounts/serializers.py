"""Serializers for accounts app."""
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.conf import settings
from django.utils import timezone
from .models import User, OtpCode, Role


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    branch_name = serializers.CharField(source='branch.name', read_only=True, default='')
    tenant_name = serializers.CharField(source='tenant.name', read_only=True, default='')

    class Meta:
        model = User
        fields = [
            'id', 'phone', 'email', 'first_name', 'last_name', 'full_name',
            'role', 'phone_verified', 'email_verified', 'tenant', 'tenant_name',
            'branch', 'branch_name', 'preferred_language', 'avatar',
            'mfa_enabled', 'is_active', 'date_joined', 'last_login',
            'privacy_consent_version', 'marketing_consent',
        ]
        read_only_fields = [
            'id', 'phone_verified', 'email_verified', 'tenant', 'branch',
            'mfa_enabled', 'is_active', 'date_joined', 'last_login',
            'privacy_consent_version',
        ]


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'preferred_language', 'avatar', 'marketing_consent']


class OtpRequestSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=15)
    purpose = serializers.ChoiceField(choices=OtpCode.PURPOSE_CHOICES, default='login')

    def validate_phone(self, value):
        # Normalise to +91XXXXXXXXXX
        v = value.strip()
        if v.startswith('+91') and len(v) == 13:
            return v
        if v.startswith('91') and len(v) == 12:
            return '+' + v
        if v.startswith('0') and len(v) == 11:
            return '+91' + v[1:]
        if len(v) == 10:
            return '+91' + v
        raise serializers.ValidationError('Invalid Indian mobile number')


class OtpVerifySerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=15)
    code = serializers.CharField(min_length=4, max_length=8)
    purpose = serializers.ChoiceField(choices=OtpCode.PURPOSE_CHOICES, default='login')

    def validate(self, attrs):
        phone = attrs.get('phone')
        # Normalise
        if phone.startswith('+91'):
            pass
        elif phone.startswith('91') and len(phone) == 12:
            attrs['phone'] = '+' + phone
        elif phone.startswith('0') and len(phone) == 11:
            attrs['phone'] = '+91' + phone[1:]
        elif len(phone) == 10:
            attrs['phone'] = '+91' + phone
        return attrs


class CustomerOnboardingSerializer(serializers.ModelSerializer):
    """Used after OTP verify if user is new — creates Customer role user."""
    class Meta:
        model = User
        fields = ['phone', 'first_name', 'last_name', 'email', 'preferred_language', 'marketing_consent']
        extra_kwargs = {
            'first_name': {'required': True},
            'phone': {'required': True},
        }


class StaffCreateSerializer(serializers.ModelSerializer):
    """Super-admin / branch-manager create staff accounts."""
    class Meta:
        model = User
        fields = [
            'phone', 'email', 'first_name', 'last_name', 'role',
            'tenant', 'branch', 'preferred_language',
        ]
        extra_kwargs = {'password': {'write_only': True, 'required': False}}


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """JWT that includes role + tenant + phone_verified claims."""
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['role'] = user.role
        token['phone'] = user.phone
        token['phone_verified'] = user.phone_verified
        token['tenant_id'] = user.tenant_id
        token['branch_id'] = user.branch_id
        token['name'] = user.full_name
        return token

    def validate(self, attrs):
        # Disable default username/password validation (we use OTP flow)
        raise serializers.ValidationError(
            'Use /api/auth/otp/request and /api/auth/otp/verify for login.'
        )


class MfaSetupSerializer(serializers.Serializer):
    """Returns TOTP secret + QR URL for staff MFA enrollment."""
    secret = serializers.CharField()
    qr_url = serializers.CharField()
    manual_entry = serializers.CharField()
