"""Public support URLs — contact page, FAQ listing."""
from django.urls import path
from django.views.generic import TemplateView, ListView
from .models import FaqArticle

app_name = 'support_public'

urlpatterns = [
    path('', TemplateView.as_view(template_name='public/contact.html'), name='contact'),
    path('faqs/', ListView.as_view(template_name='public/faqs.html', model=FaqArticle,
                                    context_object_name='faqs'), name='faqs'),
]
