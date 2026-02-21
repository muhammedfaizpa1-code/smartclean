from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Service, Booking
from apps.core.models import PricingRule

User = get_user_model()

class BookingModelTest(TestCase):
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
        self.pricing_rule = PricingRule.objects.create(
            name='Default',
            price_per_room=10.00,
            price_per_sqft=0.50
        )
    
    def test_booking_creation(self):
        booking = Booking.objects.create(
            customer=self.customer,
            service=self.service,
            house_area=1000.00,
            number_of_rooms=3,
            scheduled_date='2024-01-15',
            scheduled_time='10:00:00',
            base_price=530.00
        )
        self.assertEqual(booking.customer, self.customer)
        self.assertEqual(booking.total_price, 530.00)