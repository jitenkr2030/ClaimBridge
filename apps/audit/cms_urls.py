from django.urls import path
from django.views.generic import TemplateView

app_name = 'audit_cms'

urlpatterns = [
    path('', TemplateView.as_view(template_name='staff/audit.html'), name='list'),
    path('data-requests/', TemplateView.as_view(template_name='staff/data_requests.html'), name='data-requests'),
    path('breaches/', TemplateView.as_view(template_name='staff/breaches.html'), name='breaches'),
]
