"""
ClaimBridge root URL configuration.
Public website + customer portal = HTMX pages.
Staff CMS = HTMX pages.
Mobile app + advocate/partner integrations = REST API under /api/.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView


urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),

    # Auth (OTP + JWT)
    path('accounts/', include('apps.accounts.urls')),
    path('api/auth/', include('apps.accounts.api_urls')),

    # API (mobile + integrations)
    path('api/', include([
        path('', include('apps.tenants.api_urls')),
        path('', include('apps.customers.api_urls')),
        path('', include('apps.staff.api_urls')),
        path('', include('apps.advocates.api_urls')),
        path('', include('apps.partners.api_urls')),
        path('', include('apps.services.api_urls')),
        path('', include('apps.cases.api_urls')),
        path('', include('apps.documents.api_urls')),
        path('', include('apps.communications.api_urls')),
        path('', include('apps.notifications.api_urls')),
        path('', include('apps.billing.api_urls')),
        path('', include('apps.payments.api_urls')),
        path('', include('apps.recovery.api_urls')),
        path('', include('apps.appointments.api_urls')),
        path('', include('apps.audit.api_urls')),
        path('', include('apps.ai.api_urls')),
        path('', include('apps.analytics.api_urls')),
        path('', include('apps.support.api_urls')),
        path('', include('apps.integrations.api_urls')),
        path('', include('apps.chat.api_urls')),
        path('', include('apps.agreements.api_urls')),
        # Vertical APIs
        path('labour/', include('apps.labour_claims.api_urls')),
        path('bank-lien/', include('apps.bank_lien.api_urls')),
        path('banking/', include('apps.banking_disputes.api_urls')),
        path('consumer/', include('apps.consumer_claims.api_urls')),
        path('insurance/', include('apps.insurance_claims.api_urls')),
        path('loan/', include('apps.loan_disputes.api_urls')),
        path('pension/', include('apps.pension_claims.api_urls')),
        path('property/', include('apps.property_claims.api_urls')),
        path('cybercrime/', include('apps.cybercrime.api_urls')),
        path('other/', include('apps.other_claims.api_urls')),
    ])),

    # OpenAPI schema + Swagger UI
    path('api/schema/', SpectacularAPIView.as_view(), name='api-schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='api-schema'), name='api-docs'),

    # Public website
    path('', TemplateView.as_view(template_name='public/home.html'), name='home'),
    path('about/', TemplateView.as_view(template_name='public/about.html'), name='about'),
    path('services/', include(('apps.services.public_urls', 'services'), namespace='services')),
    path('how-it-works/', TemplateView.as_view(template_name='public/how_it_works.html'), name='how-it-works'),
    path('pricing/', TemplateView.as_view(template_name='public/pricing.html'), name='pricing'),
    path('contact/', include(('apps.support.public_urls', 'support'), namespace='support')),
    path('privacy/', TemplateView.as_view(template_name='public/privacy.html'), name='privacy'),
    path('terms/', TemplateView.as_view(template_name='public/terms.html'), name='terms'),
    # New public pages
    path('banking-complaints/', TemplateView.as_view(template_name='public/banking_complaints.html'), name='banking-complaints'),
    path('consumer-claims/', TemplateView.as_view(template_name='public/consumer_claims.html'), name='consumer-claims-page'),
    path('insurance-claims/', TemplateView.as_view(template_name='public/insurance_claims.html'), name='insurance-claims-page'),
    path('our-professionals/', TemplateView.as_view(template_name='public/our_professionals.html'), name='our-professionals'),
    path('knowledge-centre/', TemplateView.as_view(template_name='public/knowledge_centre.html'), name='knowledge-centre'),
    path('submit-case/', TemplateView.as_view(template_name='public/submit_case.html'), name='submit-case'),

    # Customer portal (HTMX)
    path('portal/', include('apps.customers.portal_urls')),

    # Staff CMS (HTMX)
    path('cms/', include('apps.cases.cms_urls')),
    path('cms/staff/', include('apps.staff.cms_urls')),
    path('cms/advocates/', include('apps.advocates.cms_urls')),
    path('cms/partners/', include('apps.partners.cms_urls')),
    path('cms/analytics/', include('apps.analytics.cms_urls')),
    path('cms/billing/', include('apps.billing.cms_urls')),
    path('cms/audit/', include('apps.audit.cms_urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.BASE_DIR / 'static')
