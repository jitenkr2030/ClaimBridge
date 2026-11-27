"""
Accounts API views — OTP request/verify, JWT issuance, MFA setup, me, onboarding.
"""
import pyotp
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import get_random_string
from rest_framework import status, viewsets, mixins
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from auditlog.models import LogEntry

from apps.notifications.dispatcher import NotificationDispatcher, NotificationChannel, NotificationPayload
from apps.tenants.models import Tenant
from .models import User, OtpCode, Role, OtpError
from .permissions import IsSuperAdmin, IsStaff
from .serializers import (
    UserSerializer, UserProfileUpdateSerializer,
    OtpRequestSerializer, OtpVerifySerializer, CustomerOnboardingSerializer,
    StaffCreateSerializer, MfaSetupSerializer,
)


def _get_client_ip(request):
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def _issue_jwt(user) -> dict:
    refresh = RefreshToken.for_user(user)
    user.last_login = timezone.now()
    user.last_active_at = timezone.now()
    user.save(update_fields=['last_login', 'last_active_at'])
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
        'user': UserSerializer(user).data,
    }


class OtpRequestView(APIView):
    """POST /api/auth/otp/request {phone, purpose}"""
    permission_classes = [AllowAny]
    throttle_scope = 'otp_request'

    def post(self, request):
        serializer = OtpRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data['phone']
        purpose = serializer.validated_data['purpose']

        # Resolve tenant from header or default
        tenant_slug = request.headers.get('X-Tenant-Slug', settings.DEFAULT_TENANT_SLUG)
        tenant = Tenant.objects.filter(slug=tenant_slug).first()

        try:
            otp = OtpCode.request_otp(
                phone=phone, purpose=purpose,
                ip=_get_client_ip(request),
                ua=request.META.get('HTTP_USER_AGENT', ''),
                tenant=tenant,
            )
        except OtpError as e:
            return Response({'detail': str(e)}, status=status.HTTP_429_TOO_MANY_REQUESTS)

        # Dispatch OTP via SMS (MSG91) and WhatsApp (Gupshup) — async via Celery
        # In DEBUG mode, also return the code in the response for testing.
        existing_user = User.objects.filter(phone=phone).first()
        is_new_user = existing_user is None
        NotificationDispatcher.dispatch_async(
            channel=NotificationChannel.SMS,
            payload=NotificationPayload(
                to=phone,
                template_id='otp',
                context={'otp': otp.code, 'purpose': purpose},
                tenant_id=tenant.id if tenant else None,
            ),
        )

        response_data = {
            'detail': 'OTP sent successfully.',
            'expires_in': settings.OTP_EXPIRY_SECONDS,
            'is_new_user': is_new_user,
        }
        if settings.DEBUG:
            response_data['debug_code'] = otp.code
        return Response(response_data, status=status.HTTP_200_OK)


class OtpVerifyView(APIView):
    """POST /api/auth/otp/verify {phone, code, purpose}

    On success: if user exists and is active -> JWT pair
                if user exists but inactive -> error
                if no user -> returns verified=True, requires /onboard to create account
    """
    permission_classes = [AllowAny]
    throttle_scope = 'otp_request'

    def post(self, request):
        serializer = OtpVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data['phone']
        code = serializer.validated_data['code']
        purpose = serializer.validated_data['purpose']

        # Take most recent unverified, unexpired OTP for this phone+purpose
        otp = (
            OtpCode.objects
            .filter(phone=phone, purpose=purpose, verified=False, consumed_at__isnull=True)
            .order_by('-created_at')
            .first()
        )
        if not otp:
            return Response({'detail': 'No active OTP. Please request a new one.'},
                            status=status.HTTP_404_NOT_FOUND)

        try:
            ok = otp.verify(code)
        except OtpError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        if not ok:
            remaining = settings.OTP_RETRY_LIMIT - otp.attempts
            return Response({
                'detail': 'Invalid OTP.',
                'attempts_remaining': max(0, remaining),
            }, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.filter(phone=phone).first()
        if not user:
            return Response({
                'verified': True,
                'phone': phone,
                'requires_onboarding': True,
                'detail': 'OTP verified. Complete onboarding to create your account.',
            }, status=status.HTTP_200_OK)

        if not user.is_active:
            return Response({'detail': 'Account is suspended.'},
                            status=status.HTTP_403_FORBIDDEN)

        if user.requires_mfa and purpose == 'login':
            return Response({
                'verified': True,
                'requires_mfa': True,
                'phone': phone,
                'detail': 'OTP verified. Provide MFA token to complete login.',
            }, status=status.HTTP_200_OK)

        user.phone_verified = True
        user.save(update_fields=['phone_verified'])
        return Response(_issue_jwt(user), status=status.HTTP_200_OK)


class MfaLoginView(APIView):
    """POST /api/auth/mfa/login {phone, mfa_token}"""
    permission_classes = [AllowAny]

    def post(self, request):
        phone = request.data.get('phone')
        mfa_token = request.data.get('mfa_token', '').strip()
        if not phone or not mfa_token:
            return Response({'detail': 'phone and mfa_token required.'},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            user = User.objects.get(phone=phone)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        if not user.requires_mfa:
            return Response({'detail': 'MFA not required for this account.'},
                            status=status.HTTP_400_BAD_REQUEST)
        totp = pyotp.TOTP(user.mfa_secret)
        if not totp.verify(mfa_token, valid_window=1):
            return Response({'detail': 'Invalid MFA token.'}, status=status.HTTP_400_BAD_REQUEST)
        return Response(_issue_jwt(user), status=status.HTTP_200_OK)


class CustomerOnboardingView(APIView):
    """POST /api/auth/onboard — create Customer user after OTP verified."""
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = CustomerOnboardingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        phone = data['phone']

        # Verify that an OTP was recently verified for this phone
        verified_otp = (
            OtpCode.objects
            .filter(phone=phone, verified=True, consumed_at__isnull=False,
                    expires_at__gte=timezone.now() - timezone.timedelta(minutes=15))
            .exists()
        )
        if not verified_otp:
            return Response({'detail': 'Phone not verified via OTP. Complete OTP flow first.'},
                            status=status.HTTP_403_FORBIDDEN)

        if User.objects.filter(phone=phone).exists():
            return Response({'detail': 'User already exists. Login instead.'},
                            status=status.HTTP_409_CONFLICT)

        tenant_slug = request.headers.get('X-Tenant-Slug', settings.DEFAULT_TENANT_SLUG)
        tenant = Tenant.objects.filter(slug=tenant_slug).first()
        user = User.objects.create_user(
            phone=phone,
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            email=data.get('email', ''),
            preferred_language=data.get('preferred_language', 'en'),
            marketing_consent=data.get('marketing_consent', False),
            role=Role.CUSTOMER,
            tenant=tenant,
            phone_verified=True,
            privacy_consent_version=settings.DPDP['CONSENT_VERSION'],
            privacy_consent_at=timezone.now(),
        )
        # Create Customer profile (delegates to customers app signal)
        from apps.customers.models import Customer
        Customer.objects.get_or_create(
            user=user, tenant=tenant,
            defaults={'phone': phone, 'full_name': user.full_name},
        )
        return Response(_issue_jwt(user), status=status.HTTP_201_CREATED)


class StaffCreateView(APIView):
    """POST /api/auth/staff — Super admin creates staff accounts."""
    permission_classes = [IsSuperAdmin]

    def post(self, request):
        serializer = StaffCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        phone = data['phone']
        if User.objects.filter(phone=phone).exists():
            return Response({'detail': 'User exists.'}, status=status.HTTP_409_CONFLICT)
        # Generate random initial password (user must reset via OTP)
        password = get_random_string(16)
        user = User.objects.create_user(
            phone=phone, password=password,
            email=data.get('email', ''),
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            role=data['role'],
            tenant=data.get('tenant'),
            branch=data.get('branch'),
            phone_verified=True,
            is_active=True,
            is_staff=data['role'] in {Role.SUPER_ADMIN, Role.BRANCH_MANAGER},
        )
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class MeView(APIView):
    """GET /api/auth/me — current user profile."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserProfileUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)


class MfaSetupView(APIView):
    """GET /api/auth/mfa/setup — generate TOTP secret for staff user.
    POST /api/auth/mfa/setup {token} — verify and enable MFA."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.requires_mfa:
            return Response({'detail': 'MFA already enabled.'}, status=status.HTTP_400_BAD_REQUEST)
        secret = pyotp.random_base32()
        # Stash secret on user but don't enable yet
        request.user.mfa_secret = secret
        request.user.save(update_fields=['mfa_secret'])
        totp = pyotp.TOTP(secret)
        provisioning_uri = totp.provisioning_uri(
            name=request.user.phone, issuer_name='ClaimBridge'
        )
        return Response(MfaSetupSerializer({
            'secret': secret,
            'qr_url': provisioning_uri,
            'manual_entry': secret,
        }).data)

    def post(self, request):
        token = request.data.get('token', '').strip()
        if not request.user.mfa_secret:
            return Response({'detail': 'Setup not initiated. Call GET first.'},
                            status=status.HTTP_400_BAD_REQUEST)
        totp = pyotp.TOTP(request.user.mfa_secret)
        if not totp.verify(token, valid_window=1):
            return Response({'detail': 'Invalid token.'}, status=status.HTTP_400_BAD_REQUEST)
        request.user.mfa_enabled = True
        request.user.save(update_fields=['mfa_enabled'])
        return Response({'detail': 'MFA enabled successfully.'})


class LogoutView(APIView):
    """POST /api/auth/logout — blacklist refresh token."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh = request.data.get('refresh')
        if not refresh:
            return Response({'detail': 'refresh token required.'},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            from rest_framework_simplejwt.tokens import RefreshToken
            token = RefreshToken(refresh)
            token.blacklist()
        except Exception:
            return Response({'detail': 'Invalid token.'}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'detail': 'Logged out.'}, status=status.HTTP_200_OK)
