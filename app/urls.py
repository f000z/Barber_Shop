from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    barber_list,
    haircut_list,
    create_booking,
    booking_list,
    AvailableTimeViewSet,
    request_sms_code,
    verify_sms_code,
    BookingViewSet
)

router = DefaultRouter()
router.register(r'availabletimes', AvailableTimeViewSet, basename='availabletimes')
router.register(r'bookings', BookingViewSet, basename='bookings')

urlpatterns = [
    path('barbers-list/', barber_list, name='barber_list'),
    path('haircuts-list/', haircut_list, name='haircut_list'),
    path('create-bookings/', create_booking, name='create_booking'),
    path('all-bookings/', booking_list, name='booking_list'),
    path('request-sms-code/', request_sms_code, name='request_sms_code'),
    path('verify-sms-code/', verify_sms_code, name='verify_sms_code'),
    path('', include(router.urls)),
]
