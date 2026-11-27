from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .serializers import AppointmentViewSet
from .ical import ical_feed_view, my_ical_url, case_ical_view

app_name = 'appointments_api'

router = DefaultRouter()
router.register('appointments', AppointmentViewSet, basename='appointment')

urlpatterns = [
    path('', include(router.urls)),
    # iCal feeds
    path('appointments/ical/me/', my_ical_url, name='my-ical-url'),
    path('appointments/ical/<str:token>/', ical_feed_view, name='ical-feed'),
    path('appointments/case/<int:case_id>/ical/', case_ical_view, name='case-ical'),
]
