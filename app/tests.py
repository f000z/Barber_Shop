from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Barber, Haircut, AvailableTime, SMSCode, Booking
from django.core.files.uploadedfile import SimpleUploadedFile
from datetime import date, timedelta

class BookingAPITestCase(APITestCase):

    def setUp(self):
        # Create a simple image file for testing
        test_image = SimpleUploadedFile(
            "test_barber.jpg",
            b"file_content",
            content_type="image/jpeg"
        )

        # Create barber with all required fields
        self.barber = Barber.objects.create(
            name="Test Barber",
            image=test_image,
            contact="+998901234567",
            location_lat=41.311081,
            location_lng=69.240562,
            is_active=True
        )

        # Create haircut
        self.haircut = Haircut.objects.create(
            name="Test Haircut",
            price=100,
            image_url="https://example.com/haircut.jpg"
        )

        # Create available time (future date)
        self.available_time = AvailableTime.objects.create(
            date=date.today() + timedelta(days=7),
            time="12:00"
        )

        # Add available time to barber
        self.barber.available_times.add(self.available_time)

    def test_request_sms_code(self):
        url = reverse('request_sms_code')
        data = {'phone': '+998901234567'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(SMSCode.objects.filter(phone='+998901234567').exists())

    def test_verify_sms_code(self):
        sms = SMSCode.objects.create(phone='+998901234567', code='1234')
        url = reverse('verify_sms_code')
        data = {'phone': sms.phone, 'code': sms.code}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        sms.refresh_from_db()
        self.assertTrue(sms.is_verified)

    def test_create_booking(self):
        sms = SMSCode.objects.create(phone='+998901234567', code='1234', is_verified=True)
        url = reverse('create_booking')
        data = {
            'barber': self.barber.id,
            'haircut': self.haircut.id,
            'available_time': self.available_time.id,
            'phone': sms.phone
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Booking.objects.filter(phone=sms.phone).exists())
        booking = Booking.objects.get(phone=sms.phone)
        self.assertEqual(booking.barber, self.barber)
        self.assertEqual(booking.haircut, self.haircut)
        self.assertEqual(booking.available_time, self.available_time)

    def test_barber_list(self):
        url = reverse('barber_list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

    def test_haircut_list(self):
        url = reverse('haircut_list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

    def test_create_booking_with_unverified_phone(self):
        url = reverse('create_booking')
        data = {
            'barber': self.barber.id,
            'haircut': self.haircut.id,
            'available_time': self.available_time.id,
            'phone': '+998901234567'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Telefon raqam SMS orqali tasdiqlanmagan.', str(response.data))

    def test_create_booking_with_taken_time(self):
        sms = SMSCode.objects.create(phone='+998901234567', code='1234', is_verified=True)
        Booking.objects.create(
            barber=self.barber,
            haircut=self.haircut,
            available_time=self.available_time,
            phone=sms.phone
        )
        url = reverse('create_booking')
        data = {
            'barber': self.barber.id,
            'haircut': self.haircut.id,
            'available_time': self.available_time.id,
            'phone': sms.phone
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Bu vaqt allaqachon band qilingan.', str(response.data))
