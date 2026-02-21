from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Review
from apps.bookings.models import Booking, Service

User = get_user_model()

class ReviewModelTest(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username='customer',
            email='customer@test.com',
            password='testpass123',
            user_type='customer'
        )
        self.worker = User.objects.create_user(
            username='worker',
            email='worker@test.com',
            password='testpass123',
            user_type='worker'
        )
        self.service = Service.objects.create(
            name='Standard Cleaning',
            description='Basic cleaning service',
            base_price=50.00
        )
        self.booking = Booking.objects.create(
            customer=self.customer,
            worker=self.worker,
            service=self.service,
            house_area=1000.00,
            number_of_rooms=3,
            scheduled_date='2024-01-15',
            scheduled_time='10:00:00',
            base_price=530.00,
            status='completed'
        )
    
    def test_review_creation(self):
        review = Review.objects.create(
            booking=self.booking,
            customer=self.customer,
            worker=self.worker,
            rating=5,
            comment='Excellent service!'
        )
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.comment, 'Excellent service!')