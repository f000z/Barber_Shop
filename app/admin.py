from django.contrib import admin
from django import forms
from .models import Booking, Barber, Haircut, SocialLink, AvailableTime, phone_regex, SMSCode
import re

def format_phone(phone):
    match = re.match(r'^\+998(\d{2})(\d{3})(\d{2})(\d{2})$', phone)
    if match:
        return f'+998 {match.group(1)} {match.group(2)} {match.group(3)} {match.group(4)}'
    return phone

class BookingAdminForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = '__all__'

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        phone_regex(phone)
        return format_phone(phone)

class BookingAdmin(admin.ModelAdmin):
    form = BookingAdminForm
    list_display = ('phone', 'barber', 'haircut', 'available_time', 'created_at')
    search_fields = ('phone', )
    list_filter = ('barber', 'available_time')

@admin.register(Haircut)
class HaircutAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'discount_price', 'duration')
    search_fields = ('name',)

@admin.register(Barber)
class BarberAdmin(admin.ModelAdmin):
    filter_horizontal = ('available_times',)

@admin.register(SocialLink)
class SocialLinkAdmin(admin.ModelAdmin):
    list_display = ('name', 'barber', 'link')

@admin.register(AvailableTime)
class AvailableTimeAdmin(admin.ModelAdmin):
    list_display = ('date', 'time')

@admin.register(SMSCode)
class SMSCodeAdmin(admin.ModelAdmin):
    list_display = ('phone', 'code', 'is_verified', 'created_at')
    search_fields = ('phone', )
