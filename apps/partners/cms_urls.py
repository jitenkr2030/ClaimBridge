from django.urls import path
from django.views.generic import TemplateView

app_name = 'partners_cms'

urlpatterns = [
    path('', TemplateView.as_view(template_name='staff/partners.html'), name='list'),
]
