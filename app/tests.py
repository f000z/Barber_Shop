from django.utils import timezone
from rest_framework import status
from .models import Barber, Haircut, AvailableTime, SMSCode, Booking
from django.urls import reverse
from rest_framework.test import APITestCase


class BookingTests(APITestCase):
    def setUp(self):
        # Barber va slot yaratamiz
        self.barber = Barber.objects.create(name="Ali", contact="+998901234567")
        self.slot = AvailableTime.objects.create(
            barber=self.barber,
            date="2025-06-21",
            time="14:00"
        )
        # Telefon raqamini oldindan SMS orqali tasdiqlangan qilib belgilaymiz
        SMSCode.objects.create(
            phone="+998901234567",
            code="000000",
            is_verified=True
        )

    def test_double_booking_prevention(self):
        data = {
            "first_name": "Fayoz",
            "last_name": "Tolibov",
            "phone": "+998901234567",
            "barber": self.barber.id,
            "haircut": None,
            "available_time": self.slot.id
        }
        url = reverse('booking-list')
        # Birinchi band qilish
        response1 = self.client.post(url, data, format='json')
        self.assertEqual(response1.status_code, 201)
        # Ikkinchi urinishda xato qaytishi kerak
        response2 = self.client.post(url, data, format='json')
        self.assertEqual(response2.status_code, 400)
        self.assertIn('Bu vaqt allaqachon band qilingan.', str(response2.data))


class BookingAPITestCase(APITestCase):
    def setUp(self):
        self.barber = Barber.objects.create(name="Test Barber")
        self.available_time = AvailableTime.objects.create(
            barber=self.barber,
            date=timezone.now().date(),
            time=timezone.now().time()
        )
        self.haircut = Haircut.objects.create(name="Test Haircut", price=100000)
        self.phone_number = "+998901234567"

    def test_request_sms_code(self):
        url = reverse('request-sms-code')
        data = {'phone': self.phone_number}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(SMSCode.objects.filter(phone=self.phone_number).exists())

    def test_verify_sms_code(self):
        sms = SMSCode.objects.create(phone=self.phone_number, code='1234')
        url = reverse('verify-sms-code')
        data = {'phone': sms.phone, 'code': sms.code}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        sms.refresh_from_db()
        self.assertTrue(sms.is_verified)

    def test_create_booking(self):
        # Telefon avval tasdiqlangan
        sms = SMSCode.objects.create(phone=self.phone_number, code='1234', is_verified=True)
        url = reverse('booking-list')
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
        url = reverse('barber-list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

    def test_haircut_list(self):
        url = reverse('haircut-list')
        response = self.client.get(url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

    def test_create_booking_with_unverified_phone(self):
        url = reverse('booking-list')
        data = {
            'barber': self.barber.id,
            'haircut': self.haircut.id,
            'available_time': self.available_time.id,
            'phone': self.phone_number  # bu raqam hali tasdiqlanmagan
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Telefon raqam SMS orqali tasdiqlanmagan.', str(response.data))

    def test_create_booking_with_taken_time(self):
        # Telefon tasdiqlangan holatda, allaqachon band bo‘lgan vaqt uchun sinov
        sms = SMSCode.objects.create(phone=self.phone_number, code='1234', is_verified=True)
        Booking.objects.create(
            barber=self.barber,
            haircut=self.haircut,
            available_time=self.available_time,
            phone=sms.phone
        )
        url = reverse('booking-list')
        data = {
            'barber': self.barber.id,
            'haircut': self.haircut.id,
            'available_time': self.available_time.id,
            'phone': sms.phone
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Bu vaqt allaqachon band qilingan.', str(response.data))
