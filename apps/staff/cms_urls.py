"""Staff CMS URLs (HTMX)."""
from django.urls import path
from django.views.generic import TemplateView

app_name = 'staff_cms'

urlpatterns = [
    path('', TemplateView.as_view(template_name='staff/employees.html'), name='employees'),
    path('branches/', TemplateView.as_view(template_name='staff/branches.html'), name='branches'),
]
