from datetime import timedelta
import re
from django.contrib.auth.models import User
from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone

phone_regex = RegexValidator(
    regex=r'^\+998[-\s]?\d{2}[-\s]?\d{3}[-\s]?\d{2}[-\s]?\d{2}$',
    message="Telefon raqamini quyidagi formatda kiriting: +998901234567 yoki +998 90 123 45 67"
)

class SMSCode(models.Model):
    phone = models.CharField(max_length=20)
    code = models.CharField(max_length=6)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        self.phone = re.sub(r'[\s-]', '', self.phone) # normalize
        super().save(*args, **kwargs)

    def is_expired(self):
        return timezone.now() > self.created_at + timedelta(seconds=30)

    @staticmethod
    def generate_code():
        from random import randint
        return f"{randint(100000, 999999)}"

    def __str__(self):
        return f"{self.phone} - {self.code} ({'✔' if self.is_verified else '✘'})"


class Barber(models.Model):
    name = models.CharField(max_length=100)
    image = models.ImageField(upload_to='media/barber_images/', default='media/barber_images/default.jpg')
    contact = models.CharField(validators=[phone_regex], max_length=20)
    location_lat = models.FloatField(default=41.12345678)
    location_lng = models.FloatField(default=69.240562)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

class AvailableTime(models.Model):
    barber = models.ForeignKey(Barber, related_name='available_times', on_delete=models.CASCADE)
    date = models.DateField()
    time = models.TimeField()

    def is_booked(self):
        return self.bookings.exists()

    def __str__(self):
        return f"{self.date} {self.time} — {self.barber.name}"

class SocialLink(models.Model):
    barber = models.ForeignKey(Barber, related_name='socials', on_delete=models.CASCADE)
    name = models.CharField(max_length=50)
    link = models.URLField()
    icon = models.URLField()

    def __str__(self):
        return f"{self.name} ({self.barber.name})"

class Haircut(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(null=True, blank=True)
    discount_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    duration = models.PositiveIntegerField(null=True, blank=True)
    image_url = models.URLField(default='https://cdn-icons-png.flaticon.com/512/2922/2922510.png')

    def __str__(self):
        return self.name

class Booking(models.Model):
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    first_name = models.CharField(max_length=100, null=True, blank=True)
    last_name = models.CharField(max_length=100, null=True, blank=True)
    phone = models.CharField(validators=[phone_regex], max_length=20, null=True)
    barber = models.ForeignKey(Barber, on_delete=models.CASCADE)
    haircut = models.ForeignKey(Haircut, on_delete=models.SET_NULL, null=True)
    available_time = models.ForeignKey(AvailableTime, on_delete=models.CASCADE, related_name='bookings')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['available_time'], name='unique_available_time_booking')
        ]

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.phone}) @ {self.available_time}"

