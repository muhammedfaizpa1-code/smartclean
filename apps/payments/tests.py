from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Payment, Invoice
from apps.bookings.models import Booking, Service

User = get_user_model()

class PaymentModelTest(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username='customer',
            email='customer@test.com',
            password='testpass123',
            user_type='customer'
        )
        self.service = Service.objects.create(
            name='Standard Cleaning',
            description='Basic cleaning service',
            base_price=50.00
        )
        self.booking = Booking.objects.create(
            customer=self.customer,
            service=self.service,
            house_area=1000.00,
            number_of_rooms=3,
            scheduled_date='2024-01-15',
            scheduled_time='10:00:00',
            base_price=530.00
        )
    
    def test_payment_creation(self):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            amount=530.00,
            payment_method='card',
            transaction_id='TXN123456789',
            status='completed'
        )
        self.assertEqual(payment.amount, 530.00)
        self.assertEqual(payment.status, 'completed')