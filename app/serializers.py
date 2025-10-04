from rest_framework import serializers
from .models import Barber, SocialLink, AvailableTime, Haircut, Booking, SMSCode, phone_regex

class SocialLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = SocialLink
        fields = ['name', 'link', 'icon']

class AvailableTimeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AvailableTime
        fields = ['id', 'date', 'time']

class BarberSerializer(serializers.ModelSerializer):
    socials = SocialLinkSerializer(many=True, read_only=True)
    availabletimes = AvailableTimeSerializer(many=True, read_only=True, source='available_times')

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

    class Meta:
        model = Booking
        fields = '__all__'
        read_only_fields = ['id']

    def get_available_time_display(self, obj):
        return f"{obj.available_time.date} {obj.available_time.time}"

    def validate_phone(self, value):
        phone_regex(value)
        return value

    def validate(self, data):
        barber = data['barber']
        available_time = data['available_time']
        phone = data['phone']

        if not barber.available_times.filter(id=available_time.id).exists():
            raise serializers.ValidationError("This time is not available for the selected barber.")

        if Booking.objects.filter(available_time=available_time).exists():
            raise serializers.ValidationError("Bu vaqt allaqachon band qilingan.")

        sms_qs = SMSCode.objects.filter(phone=phone, is_verified=True).order_by('-created_at')
        if not sms_qs.exists():
            raise serializers.ValidationError("Telefon raqam SMS orqali tasdiqlanmagan.")

        sms_obj = sms_qs.first()
        if sms_obj.is_expired():
            raise serializers.ValidationError("Telefon raqam tasdiqlash muddati tugagan. Yangi kod so'rang.")

        return data

class SMSCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = SMSCode
        fields = ['phone', 'code', 'is_verified', 'created_at']
        read_only_fields = ['is_verified', 'created_at']
