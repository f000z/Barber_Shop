from rest_framework.decorators import api_view, permission_classes, action, throttle_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser, AllowAny
from rest_framework.throttling import AnonRateThrottle
from rest_framework import viewsets
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from .models import Barber, Haircut, Booking, AvailableTime, SMSCode
from .serializers import BarberSerializer, HaircutSerializer, BookingSerializer, AvailableTimeSerializer, SMSCodeSerializer


class SMSCodeThrottle(AnonRateThrottle):
    rate = '3/minute'


class AvailableTimeViewSet(viewsets.ModelViewSet):
    queryset = AvailableTime.objects.all()
    serializer_class = AvailableTimeSerializer

    def get_permissions(self):
        if self.action == 'list':
            return [AllowAny()]
        return [IsAdminUser()]


@swagger_auto_schema(
    method='get',
    operation_description="Faol barberlar ro‘yxatini qaytaradi.",
    responses={200: BarberSerializer(many=True)},
    tags=['Barber']
)
@api_view(['GET'])
@permission_classes([AllowAny])
def barber_list(request):
    barbers = Barber.objects.filter(is_active=True)
    serializer = BarberSerializer(barbers, many=True)
    return Response(serializer.data)


@swagger_auto_schema(
    method='get',
    operation_description="Hamma turdagi soch turmaklari ro‘yxati.",
    responses={200: HaircutSerializer(many=True)},
    tags=['Haircut']
)
@api_view(['GET'])
@permission_classes([AllowAny])
def haircut_list(request):
    haircuts = Haircut.objects.all()
    serializer = HaircutSerializer(haircuts, many=True)
    return Response(serializer.data)


@swagger_auto_schema(
    method='post',
    request_body=BookingSerializer,
    operation_description="Yangi booking yaratadi. Telefon raqam SMS orqali tasdiqlangan bo‘lishi shart.",
    responses={201: BookingSerializer, 400: 'Xatolik'},
    tags=['Booking']
)
@api_view(['POST'])
@permission_classes([AllowAny])
def create_booking(request):
    serializer = BookingSerializer(data=request.data)
    if serializer.is_valid():
        booking = serializer.save()
        return Response(serializer.data, status=201)
    return Response(serializer.errors, status=400)


@swagger_auto_schema(
    method='get',
    operation_description="Barcha booking lar ro‘yxatini ko‘rsatadi. Faqat adminlarga.",
    responses={200: BookingSerializer(many=True)},
    tags=['Booking']
)
@api_view(['GET'])
@permission_classes([IsAdminUser])
def booking_list(request):
    bookings = Booking.objects.all()
    serializer = BookingSerializer(bookings, many=True)
    return Response(serializer.data)


def send_sms_mock(phone, code):
    print(f"📲 Mock SMS: {phone} ga kod yuborildi: {code}")


@swagger_auto_schema(
    method='post',
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['phone'],
        properties={'phone': openapi.Schema(type=openapi.TYPE_STRING)}
    ),
    operation_description="SMS code so‘rash uchun telefon raqam yuboriladi.",
    responses={201: SMSCodeSerializer, 400: 'Xatolik'},
    tags=['SMS']
)
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([SMSCodeThrottle])
def request_sms_code(request):
    phone = request.data.get('phone')
    if not phone:
        return Response({'error': 'Telefon raqamini yuboring'}, status=400)

    code = SMSCode.generate_code()
    sms_obj = SMSCode.objects.create(phone=phone, code=code)

    send_sms_mock(phone, code)

    serializer = SMSCodeSerializer(sms_obj)
    return Response(serializer.data, status=201)


@swagger_auto_schema(
    method='post',
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['phone', 'code'],
        properties={
            'phone': openapi.Schema(type=openapi.TYPE_STRING),
            'code': openapi.Schema(type=openapi.TYPE_STRING)
        }
    ),
    operation_description="SMS code ni tasdiqlash.",
    responses={200: 'Kod tasdiqlandi', 400: 'Xatolik'},
    tags=['SMS']
)
@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([SMSCodeThrottle])
def verify_sms_code(request):
    phone = request.data.get('phone')
    code = request.data.get('code')

    if not phone or not code:
        return Response({'error': 'Telefon raqam va kodni yuboring'}, status=400)

    try:
        sms_obj = SMSCode.objects.filter(phone=phone, code=code, is_verified=False).latest('created_at')
    except SMSCode.DoesNotExist:
        return Response({'error': 'Kod noto‘g‘ri yoki topilmadi'}, status=400)

    if sms_obj.is_expired():
        return Response({'error': 'Kod muddati tugagan'}, status=400)

    sms_obj.is_verified = True
    sms_obj.save()

    return Response({'message': 'Kod tasdiqlandi'}, status=200)


class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer

    def get_permissions(self):
        if self.action in ['create', 'reschedule']:
            return [AllowAny()]
        if self.action in ['destroy', 'update', 'partial_update']:
            return [IsAdminUser()]
        return [IsAdminUser()]

    @swagger_auto_schema(
        operation_description="Booking ni qayta rejalashtirish (reschedule).",
        request_body=BookingSerializer,
        responses={200: BookingSerializer, 400: 'Xatolik'},
        tags=['Booking']
    )
    @action(detail=True, methods=['patch'], permission_classes=[AllowAny])
    def reschedule(self, request, pk=None):
        booking = self.get_object()
        serializer = BookingSerializer(booking, data=request.data, partial=True)
        if serializer.is_valid():
            new_available_time = serializer.validated_data.get('available_time')

            if new_available_time:
                barber = booking.barber
                if not barber.available_times.filter(id=new_available_time.id).exists():
                    return Response({'error': 'Yangi vaqt tanlangan barber uchun mavjud emas.'}, status=400)

                if Booking.objects.filter(available_time=new_available_time).exists():
                    return Response({'error': 'Yangi vaqt allaqachon band qilingan.'}, status=400)

            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=400)
