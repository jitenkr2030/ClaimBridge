"""Accounts API URLs (mounted under /api/auth/)."""
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    OtpRequestView, OtpVerifyView, MfaLoginView, CustomerOnboardingView,
    StaffCreateView, MeView, MfaSetupView, LogoutView,
)

app_name = 'accounts_api'

urlpatterns = [
    path('otp/request', OtpRequestView.as_view(), name='otp-request'),
    path('otp/verify', OtpVerifyView.as_view(), name='otp-verify'),
    path('mfa/login', MfaLoginView.as_view(), name='mfa-login'),
    path('mfa/setup', MfaSetupView.as_view(), name='mfa-setup'),
    path('onboard', CustomerOnboardingView.as_view(), name='onboard'),
    path('staff', StaffCreateView.as_view(), name='staff-create'),
    path('me', MeView.as_view(), name='me'),
    path('refresh', TokenRefreshView.as_view(), name='token-refresh'),
    path('logout', LogoutView.as_view(), name='logout'),
]
