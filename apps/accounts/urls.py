"""Accounts URLs for web (HTMX pages) — login, OTP, profile."""
from django.urls import path
from django.views.generic import TemplateView

app_name = 'accounts'

urlpatterns = [
    path('login/', TemplateView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', TemplateView.as_view(template_name='registration/logged_out.html'), name='logout'),
    path('profile/', TemplateView.as_view(template_name='registration/profile.html'), name='profile'),
]
