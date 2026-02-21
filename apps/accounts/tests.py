from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Role

User = get_user_model()

class UserModelTest(TestCase):
    def test_create_customer(self):
        customer_role = Role.objects.create(name='customer')
        user = User.objects.create_user(
            username='testcustomer',
            email='customer@test.com',
            password='testpass123',
            role=customer_role
        )
        self.assertEqual(user.user_type, 'customer')
    
    def test_create_worker(self):
        worker_role = Role.objects.create(name='worker')
        user = User.objects.create_user(
            username='testworker',
            email='worker@test.com',
            password='testpass123',
            role=worker_role
        )
        self.assertEqual(user.user_type, 'worker')