from datetime import timedelta

from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone
import random

phone_regex = RegexValidator(
    regex=r'^\+998\d{9}$',
    message="Telefon raqamini quyidagi formatda kiriting: +998 va 9 ta raqam, masalan: +998901234567"
)

class SMSCode(models.Model):
    phone = models.CharField(max_length=20)
    code = models.CharField(max_length=6)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_expired(self):
        return timezone.now() > self.created_at + timedelta(seconds=30)

    @staticmethod
    def generate_code():
        from random import randint
        return f"{randint(100000, 999999)}"

    def __str__(self):
        return f"{self.phone} - {self.code} (verified: {self.is_verified})"

class AvailableTime(models.Model):
    date = models.DateField()
    time = models.TimeField()

    def __str__(self):
        return f"{self.date} {self.time}"

class Barber(models.Model):
    name = models.CharField(max_length=100)
    image = models.ImageField(upload_to='media/barber_images')
    contact = models.CharField(validators=[phone_regex], max_length=20)
    location_lat = models.FloatField()
    location_lng = models.FloatField()
    is_active = models.BooleanField(default=True)
    available_times = models.ManyToManyField(AvailableTime, related_name='barbers')

    def __str__(self):
        return self.name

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
    image_url = models.URLField(default="https://cdn-icons-png.flaticon.com/512/2922/2922510.png")

    def __str__(self):
        return self.name

class Booking(models.Model):
    phone = models.CharField(validators=[phone_regex], max_length=20)
    barber = models.ForeignKey(Barber, on_delete=models.CASCADE)
    haircut = models.ForeignKey(Haircut, on_delete=models.SET_NULL, null=True)
    available_time = models.ForeignKey(AvailableTime, on_delete=models.CASCADE, related_name='bookings')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Booking {self.phone} - {self.available_time}"
