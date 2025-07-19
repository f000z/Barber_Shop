from django.db import transaction
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework import viewsets, status
from rest_framework.permissions import IsAdminUser, AllowAny, IsAuthenticated
from rest_framework.exceptions import ValidationError
from rest_framework.authtoken.models import Token
from django.contrib.auth.models import User
from .models import Barber, Haircut, Booking, AvailableTime, SMSCode
from .permissions import IsOwnerOrAdmin
from .serializers import (
    BarberSerializer, HaircutSerializer, BookingSerializer,
    AvailableTimeSerializer, SMSCodeSerializer
)
from re import sub

class SMSCodeThrottle(AnonRateThrottle):
    rate = '3/minute'


# AvailableTime View
class AvailableTimeViewSet(viewsets.ModelViewSet):
    serializer_class = AvailableTimeSerializer

    def get_queryset(self):
        barber_id = self.request.query_params.get('barber')
        if barber_id:
            return AvailableTime.objects.filter(barber_id=barber_id, bookings__isnull=True)
        return AvailableTime.objects.filter(bookings__isnull=True)

    def get_permissions(self):
        if self.action == 'list':
            return [AllowAny()]
        return [IsAdminUser()]


# Booking View
class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [AllowAny()]
        if self.action in ['update', 'partial_update', 'destroy']:
            return [IsAuthenticated()]
        if self.action == 'retrieve':
            return [IsAuthenticated(), IsOwnerOrAdmin()]
        if self.action == 'list':
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        with transaction.atomic():
            atime = serializer.validated_data['available_time']
            phone = serializer.validated_data['phone']

            if Booking.objects.filter(available_time=atime).exists():
                raise ValidationError("Bu vaqt allaqachon band qilingan.")

            sms = SMSCode.objects.filter(phone=phone, is_verified=True).order_by('-created_at').first()
            if not sms:
                raise ValidationError("SMS kodi tasdiqlanmagan. Avval SMS kodni tasdiqlang.")

            serializer.save(user=self.request.user)

    def perform_update(self, serializer):
        with transaction.atomic():
            atime = serializer.validated_data['available_time']
            existing_booking = Booking.objects.filter(available_time=atime).exclude(id=serializer.instance.id).first()

            if existing_booking:
                raise ValidationError("Bu vaqt allaqachon band qilingan.")

            serializer.save()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            print("❌ XATOLAR:", serializer.errors)
            return Response(serializer.errors, status=400)

        print("✅ VALIDATED DATA:", serializer.validated_data)
        self.perform_create(serializer)
        return Response(serializer.data, status=201)


# --- Boshqa viewlar ---

@api_view(['GET'])
@permission_classes([AllowAny])
def barber_list(request):
    barbers = Barber.objects.filter(is_active=True)
    return Response(BarberSerializer(barbers, many=True).data)


@api_view(['GET'])
@permission_classes([AllowAny])
def haircut_list(request):
    return Response(HaircutSerializer(Haircut.objects.all(), many=True).data)


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([SMSCodeThrottle])
def request_sms_code(request):
    phone = request.data.get('phone')
    if not phone:
        return Response({'error': 'Telefon kiriting'}, status=400)

    phone = sub(r'[\s-]', '', phone)

    code = SMSCode.generate_code()
    sms = SMSCode.objects.create(phone=phone, code=code)

    print(f"SMS code -> {phone}: {code}")

    return Response(SMSCodeSerializer(sms).data, status=201)

import re

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([SMSCodeThrottle])
def verify_sms_code(request):
    phone = request.data.get('phone')
    code = request.data.get('code')

    if not phone or not code:
        return Response({'error': 'Telefon va kod kiriting'}, status=400)

    phone = re.sub(r'[\s-]', '', phone)  # <<<<< qo‘shildi

    try:
        sms = SMSCode.objects.filter(
            phone=phone, code=code, is_verified=False
        ).latest('created_at')
    except SMSCode.DoesNotExist:
        return Response({'error': 'Kod noto‘g‘ri'}, status=400)

    if sms.is_expired():
        return Response({'error': 'Kod muddati o‘tgan'}, status=400)

    sms.is_verified = True
    sms.save()

    user, _ = User.objects.get_or_create(username=phone)
    token, _ = Token.objects.get_or_create(user=user)

    return Response({'verified': True, 'token': token.key}, status=200)

