"""Customer portal HTMX URLs — /portal/..."""
from django.urls import path
from django.views.generic import TemplateView

app_name = 'customers_portal'

urlpatterns = [
    path('', TemplateView.as_view(template_name='customer/dashboard.html'), name='dashboard'),
    path('onboard/', TemplateView.as_view(template_name='customer/onboard.html'), name='onboard'),
    path('cases/', TemplateView.as_view(template_name='customer/cases.html'), name='cases'),
    path('cases/new/', TemplateView.as_view(template_name='customer/case_new.html'), name='case-new'),
    path('cases/<int:pk>/', TemplateView.as_view(template_name='customer/case_detail.html'), name='case-detail'),
    path('documents/', TemplateView.as_view(template_name='customer/documents.html'), name='documents'),
    path('payments/', TemplateView.as_view(template_name='customer/payments.html'), name='payments'),
    path('chat/', TemplateView.as_view(template_name='customer/chat.html'), name='chat'),
    path('profile/', TemplateView.as_view(template_name='customer/profile.html'), name='profile'),
]
