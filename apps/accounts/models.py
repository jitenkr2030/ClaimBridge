"""
Accounts app — User model, OTP authentication, JWT, RBAC.

User model design:
- Single User table with role field (avoid multi-table inheritance complexity).
- Each user belongs to a Tenant (multi-tenant SaaS).
- Phone is the primary identifier (India market — OTP-based auth).
- Email is optional but encouraged.

OTP flow:
1. POST /api/auth/otp/request {phone} -> creates OtpCode, dispatches via SMS (MSG91/Gupshup)
2. POST /api/auth/otp/verify {phone, code} -> verifies, returns JWT + sets phone_verified=True
3. If user does not exist, optional onboarding endpoint creates Customer/Staff profile
4. MFA via django-otp TOTP for staff/admin roles (enforced in middleware)
"""
import os
import secrets
import string
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


# ---------------------------------------------------------------------------
# Role definitions
# ---------------------------------------------------------------------------
class Role(models.TextChoices):
    """All distinct user roles across the ClaimBridge platform."""
    SUPER_ADMIN = 'super_admin', _('Super Admin')
    BRANCH_MANAGER = 'branch_manager', _('Branch Manager')
    CASE_MANAGER = 'case_manager', _('Case Manager')
    INVESTIGATION_OFFICER = 'investigation_officer', _('Investigation Officer')
    DOCUMENTATION_OFFICER = 'documentation_officer', _('Documentation Officer')
    RECOVERY_OFFICER = 'recovery_officer', _('Recovery Officer')
    CUSTOMER_SUPPORT = 'customer_support', _('Customer Support')
    ADVOCATE = 'advocate', _('Advocate')
    PARTNER = 'partner', _('Partner')
    CUSTOMER = 'customer', _('Customer')


# Group roles for permission checks
STAFF_ROLES = {
    Role.SUPER_ADMIN, Role.BRANCH_MANAGER, Role.CASE_MANAGER,
    Role.INVESTIGATION_OFFICER, Role.DOCUMENTATION_OFFICER,
    Role.RECOVERY_OFFICER, Role.CUSTOMER_SUPPORT,
}
INTERNAL_ROLES = STAFF_ROLES | {Role.SUPER_ADMIN}


class UserManager(BaseUserManager):
    """Custom manager — phone-based creation."""

    use_in_migrations = True

    def _create_user(self, phone, password=None, **extra):
        if not phone:
            raise ValueError('Phone number is required')
        user = self.model(phone=phone, **extra)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, phone, password=None, **extra):
        extra.setdefault('is_staff', False)
        extra.setdefault('is_superuser', False)
        extra.setdefault('role', Role.CUSTOMER)
        return self._create_user(phone, password, **extra)

    def create_superuser(self, phone, password=None, **extra):
        extra.setdefault('is_staff', True)
        extra.setdefault('is_superuser', True)
        extra.setdefault('role', Role.SUPER_ADMIN)
        extra.setdefault('is_active', True)
        extra.setdefault('phone_verified', True)
        if extra.get('is_staff') is not True or extra.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_staff=True and is_superuser=True')
        return self._create_user(phone, password, **extra)


class User(AbstractUser):
    """
    Primary user identity across customer / staff / advocate / partner portals.

    - username is removed (we use phone as the unique identifier)
    - email is optional
    - role drives RBAC
    - tenant_id scopes all data access (multi-tenant SaaS)
    - phone_verified is set True only after a successful OTP challenge
    - mfa_enabled / mfa_secret for TOTP on staff accounts
    """

    # Remove username (use phone instead)
    username = None
    first_name = models.CharField(_('first name'), max_length=80, blank=True)
    last_name = models.CharField(_('last name'), max_length=80, blank=True)

    phone = models.CharField(
        _('phone number'),
        max_length=15,
        unique=True,
        help_text=_('Indian mobile number, +91XXXXXXXXXX format'),
    )
    email = models.EmailField(_('email address'), blank=True)
    phone_verified = models.BooleanField(default=False)
    email_verified = models.BooleanField(default=False)

    role = models.CharField(
        max_length=32, choices=Role.choices, default=Role.CUSTOMER, db_index=True,
    )
    tenant = models.ForeignKey(
        'tenants.Tenant', on_delete=models.PROTECT,
        related_name='users', null=True, blank=True, db_index=True,
    )
    branch = models.ForeignKey(
        'staff.Branch', on_delete=models.SET_NULL,
        related_name='users', null=True, blank=True, db_index=True,
    )
    employee = models.OneToOneField(
        'staff.Employee', on_delete=models.SET_NULL,
        related_name='user_account', null=True, blank=True,
    )

    # MFA (TOTP) — required for staff roles
    mfa_enabled = models.BooleanField(default=False)
    mfa_secret = models.CharField(max_length=64, blank=True)

    # Profile metadata
    preferred_language = models.CharField(max_length=10, default='en')
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)

    # Lifecycle
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)  # Django admin access
    date_joined = models.DateTimeField(default=timezone.now)
    last_login = models.DateTimeField(null=True, blank=True)
    last_active_at = models.DateTimeField(null=True, blank=True)

    # Consent (DPDP Act)
    privacy_consent_version = models.CharField(max_length=20, blank=True)
    privacy_consent_at = models.DateTimeField(null=True, blank=True)
    marketing_consent = models.BooleanField(default=False)

    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        db_table = 'accounts_user'
        indexes = [
            models.Index(fields=['tenant', 'role']),
            models.Index(fields=['phone', 'is_active']),
        ]

    def __str__(self):
        return f'{self.get_role_display()} | {self.phone}'

    @property
    def full_name(self) -> str:
        return f'{self.first_name} {self.last_name}'.strip() or self.phone

    @property
    def is_customer(self) -> bool:
        return self.role == Role.CUSTOMER

    @property
    def is_staff_role(self) -> bool:
        return self.role in STAFF_ROLES

    @property
    def requires_mfa(self) -> bool:
        return self.role in INTERNAL_ROLES and self.mfa_enabled


# ---------------------------------------------------------------------------
# OTP
# ---------------------------------------------------------------------------
class OtpCode(models.Model):
    """
    One-time password issued for phone verification or login.

    Lifecycle:
    - created with a random numeric code
    - expires after OTP_EXPIRY_SECONDS
    - max OTP_RETRY_LIMIT attempts to verify
    - marked consumed on successful verify
    - resend cooldown enforced by OtpCode.request_otp classmethod
    """

    PURPOSE_CHOICES = [
        ('registration', 'Registration'),
        ('login', 'Login'),
        ('reset', 'Password reset'),
        ('transaction', 'Transaction confirmation'),
        ('reauth', 'Re-authentication for sensitive action'),
    ]

    phone = models.CharField(max_length=15, db_index=True)
    code = models.CharField(max_length=8)
    purpose = models.CharField(max_length=20, choices=PURPOSE_CHOICES, default='login')
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    verified = models.BooleanField(default=False)
    consumed_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(default=timezone.now)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = 'accounts_otp_code'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['phone', 'verified', 'expires_at']),
        ]

    @classmethod
    def generate_code(cls) -> str:
        length = settings.OTP_LENGTH
        return ''.join(secrets.choice(string.digits) for _ in range(length))

    @classmethod
    def request_otp(cls, phone: str, purpose: str = 'login', ip: str = None, ua: str = None, tenant=None) -> 'OtpCode':
        """Create a new OTP. Cooldown enforced — last OTP must be > OTP_RESEND_COOLDOWN_SECONDS old."""
        cooldown = timedelta(seconds=settings.OTP_RESEND_COOLDOWN_SECONDS)
        recent = cls.objects.filter(
            phone=phone, created_at__gte=timezone.now() - cooldown,
        ).first()
        if recent:
            raise OtpCooldownError(
                f'Please wait {cooldown.seconds} seconds before requesting another OTP.'
            )
        code = cls.generate_code()
        otp = cls.objects.create(
            phone=phone, code=code, purpose=purpose,
            expires_at=timezone.now() + timedelta(seconds=settings.OTP_EXPIRY_SECONDS),
            ip_address=ip, user_agent=ua or '', tenant=tenant,
        )
        return otp

    def verify(self, code: str) -> bool:
        if self.verified or self.consumed_at:
            raise OtpAlreadyUsedError('OTP has already been used')
        if self.expires_at < timezone.now():
            raise OtpExpiredError('OTP has expired')
        if self.attempts >= settings.OTP_RETRY_LIMIT:
            raise OtpMaxAttemptsError('Too many incorrect attempts')
        self.attempts += 1
        if self.code == code:
            self.verified = True
            self.consumed_at = timezone.now()
            self.save(update_fields=['attempts', 'verified', 'consumed_at'])
            return True
        self.save(update_fields=['attempts'])
        return False


class OtpError(Exception):
    """Base for OTP-related errors."""


class OtpCooldownError(OtpError): pass
class OtpExpiredError(OtpError): pass
class OtpAlreadyUsedError(OtpError): pass
class OtpMaxAttemptsError(OtpError): pass
