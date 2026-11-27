"""Public website URLs for services."""
from django.urls import path
from django.views.generic import TemplateView

app_name = 'services_public'

urlpatterns = [
    path('', TemplateView.as_view(template_name='public/services.html'), name='services'),
    path('labour/', TemplateView.as_view(template_name='public/service_labour.html'), name='labour'),
    path('bank-lien/', TemplateView.as_view(template_name='public/service_bank_lien.html'), name='bank-lien'),
]

