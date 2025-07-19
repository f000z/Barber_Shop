from django.contrib import admin
from .models import Booking, Barber, Haircut, SocialLink, AvailableTime, SMSCode
from django.utils.safestring import mark_safe


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'phone', 'barber', 'haircut', 'available_time', 'created_at', 'user', 'created_at')
    list_filter = ('barber', 'available_time__date')
    search_fields = ('phone', 'first_name', 'last_name')
    actions = ['mark_as_deleted']

    def mark_as_deleted(self, request, queryset):
        queryset.delete()
        self.message_user(request, "Tanlangan bandlovlar o'chirildi.")
    mark_as_deleted.short_description = "Tanlangan bandlovlarni o'chirish"

@admin.register(Haircut)
class HaircutAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'discount_price', 'duration')
    search_fields = ('name',)


@admin.register(Barber)
class BarberAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact', 'is_active', 'available_times_with_status')
    search_fields = ('name', 'contact')

    def available_times_with_status(self, obj):
        slots = obj.available_times.all()
        if not slots.exists():
            return "Yo'q"

        rows = ""
        for slot in slots:
            status = "🟢 <span style='color:green'>Bo'sh</span>" if not slot.is_booked() \
                     else "🔴 <span style='color:red'>Band</span>"
            rows += f"<div>{slot.date} {slot.time} — {status}</div>"

        return mark_safe(rows)

    available_times_with_status.short_description = "Slotlar (band/bo'sh)"


@admin.register(SocialLink)
class SocialLinkAdmin(admin.ModelAdmin):
    list_display = ('name', 'barber', 'link')

@admin.register(AvailableTime)
class AvailableTimeAdmin(admin.ModelAdmin):
    list_display = ('date', 'time', 'is_booked_display')

    def is_booked_display(self, obj):
        return obj.is_booked()

    is_booked_display.boolean = True
    is_booked_display.short_description = "Band qilinganmi"


@admin.register(SMSCode)
class SMSCodeAdmin(admin.ModelAdmin):
    list_display = ('phone', 'code', 'is_verified', 'created_at')
    list_filter = ('is_verified',)
    search_fields = ('phone',)


