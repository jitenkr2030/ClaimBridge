from django.urls import path
from django.views.generic import TemplateView

app_name = 'advocates_cms'

urlpatterns = [
    path('', TemplateView.as_view(template_name='staff/advocates.html'), name='list'),
    path('<int:pk>/', TemplateView.as_view(template_name='staff/advocate_detail.html'), name='detail'),
]
