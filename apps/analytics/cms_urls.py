from django.urls import path
from django.views.generic import TemplateView

app_name = 'analytics_cms'

urlpatterns = [
    path('', TemplateView.as_view(template_name='staff/analytics.html'), name='dashboard'),
]
