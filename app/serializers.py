from rest_framework import serializers
from .models import Barber, SocialLink, AvailableTime, Haircut, Booking, SMSCode, phone_regex
import re

class SocialLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = SocialLink
        fields = ['name', 'link', 'icon']

class AvailableTimeSerializer(serializers.ModelSerializer):
    is_booked = serializers.SerializerMethodField()

    class Meta:
        model = AvailableTime
        fields = ['id', 'barber', 'date', 'time', 'is_booked']

    def get_is_booked(self, obj):
        return obj.bookings.exists()


class BarberSerializer(serializers.ModelSerializer):
    socials = SocialLinkSerializer(many=True, read_only=True)
    availabletimes = AvailableTimeSerializer(
        many=True, read_only=True, source='available_times'
    )
    class Meta:
        model = Barber
        fields = '__all__'

class HaircutSerializer(serializers.ModelSerializer):
    class Meta:
        model = Haircut
        fields = '__all__'

class BookingSerializer(serializers.ModelSerializer):
    barber_name = serializers.CharField(source='barber.name', read_only=True)
    haircut_name = serializers.CharField(source='haircut.name', read_only=True)
    available_time_display = serializers.SerializerMethodField()
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())

    class Meta:
        model = Booking
        fields = [
            'id', 'first_name', 'last_name', 'phone',
            'barber', 'haircut', 'available_time',
            'barber_name', 'haircut_name', 'available_time_display',
            'user'
        ]


    def get_available_time_display(self, obj):
        return f"{obj.available_time.date} {obj.available_time.time}"

    def validate_phone(self, value):
        if not value:
            raise serializers.ValidationError("Telefon raqam kiritilmagan.")
        cleaned = re.sub(r'[\s-]', '', value)
        phone_regex(cleaned)
        return cleaned

    def validate(self, data):
        phone = data.get('phone')
        barber = data.get('barber')
        atime = data.get('available_time')

        # Telefon raqam tekshiruvi
        sms = SMSCode.objects.filter(phone=phone).order_by('-created_at').first()
        if not sms or not sms.is_verified:
            raise serializers.ValidationError("Telefon raqam SMS orqali tasdiqlanmagan.")

        # Barber uchun slot mavjudligini tekshirish
        if not barber.available_times.filter(id=atime.id).exists():
            raise serializers.ValidationError("Bu barber uchun vaqt mavjud emas.")

        # Update paytida dublikat chiqmasligi uchun:
        if self.instance:
            existing_booking = Booking.objects.filter(available_time=atime).exclude(id=self.instance.id).first()
            if existing_booking:
                raise serializers.ValidationError("Bu vaqt allaqachon band qilingan.")
        else:
            if Booking.objects.filter(available_time=atime).exists():
                raise serializers.ValidationError("Bu vaqt allaqachon band qilingan.")

        return data


class SMSCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = SMSCode
        fields = ['phone', 'code', 'is_verified', 'created_at']
        read_only_fields = ['is_verified', 'created_at']
