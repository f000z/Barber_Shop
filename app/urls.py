from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    barber_list, haircut_list,
    request_sms_code, verify_sms_code,
    AvailableTimeViewSet, BookingViewSet
)

router = DefaultRouter()
router.register(r'availabletimes', AvailableTimeViewSet, basename='availabletime')
router.register(r'bookings', BookingViewSet, basename='booking')

urlpatterns = [
    path('barbers-list/', barber_list, name='barber-list'),
    path('haircuts-list/', haircut_list, name='haircut-list'),
    path('request-sms-code/', request_sms_code, name='request-sms-code'),
    path('verify-sms-code/', verify_sms_code, name='verify-sms-code'),
    path('', include(router.urls)),
]
