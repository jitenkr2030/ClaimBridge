from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import AdvocateViewSet, AdvocateClientAuthorisationViewSet

app_name = 'advocates_api'

router = DefaultRouter()
router.register('advocates', AdvocateViewSet, basename='advocate')
router.register('advocates/authorisations', AdvocateClientAuthorisationViewSet, basename='advocate-auth')

urlpatterns = [path('', include(router.urls))]
