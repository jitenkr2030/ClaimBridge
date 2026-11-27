from django.urls import path
from django.views.generic import TemplateView

app_name = 'billing_cms'

urlpatterns = [
    path('', TemplateView.as_view(template_name='staff/billing.html'), name='list'),
]
