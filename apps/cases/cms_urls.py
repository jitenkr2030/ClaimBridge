"""Staff CMS HTMX URLs for case management."""
from django.urls import path
from django.views.generic import TemplateView

app_name = 'cases_cms'

urlpatterns = [
    path('', TemplateView.as_view(template_name='staff/cms_dashboard.html'), name='dashboard'),
    path('cases/', TemplateView.as_view(template_name='staff/case_list.html'), name='case-list'),
    path('cases/<int:pk>/', TemplateView.as_view(template_name='staff/case_detail.html'), name='case-detail'),
    path('cases/new/', TemplateView.as_view(template_name='staff/case_new.html'), name='case-new'),
    path('workflows/', TemplateView.as_view(template_name='staff/workflows.html'), name='workflows'),
    path('escalations/', TemplateView.as_view(template_name='staff/escalations.html'), name='escalations'),
]
