#!/usr/bin/env python
"""
Setup script to create demo data for SmartClean
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartclean.settings')
django.setup()

from django.contrib.auth import get_user_model
from apps.accounts.models import Role, Address
from apps.bookings.models import Service, AdditionalService
from apps.core.models import PricingRule

User = get_user_model()

def create_roles():
    """Create user roles"""
    roles = ['admin', 'customer', 'worker']
    for role_name in roles:
        role, created = Role.objects.get_or_create(name=role_name)
        if created:
            print(f"Created role: {role_name}")

def create_demo_users():
    """Create demo users"""
    # Create admin user
    admin_role = Role.objects.get(name='admin')
    if not User.objects.filter(username='admin').exists():
        admin = User.objects.create_user(
            username='admin',
            email='admin@smartclean.com',
            password='admin123',
            first_name='Admin',
            last_name='User',
            role=admin_role
        )
        print("Created admin user: admin/admin123")
    
    # Create customer user
    customer_role = Role.objects.get(name='customer')
    if not User.objects.filter(username='customer').exists():
        customer = User.objects.create_user(
            username='customer',
            email='customer@demo.com',
            password='demo123',
            first_name='John',
            last_name='Doe',
            phone='(555) 123-4567',
            role=customer_role
        )
        
        # Create a default address for the customer
        Address.objects.create(
            user=customer,
            label='Home',
            street_address='123 Main Street',
            apartment_number='Apt 2B',
            city='New York',
            state='NY',
            postal_code='10001',
            country='United States',
            is_default=True
        )
        
        print("Created customer user: customer/demo123")
    
    # Create worker user
    worker_role = Role.objects.get(name='worker')
    if not User.objects.filter(username='worker').exists():
        worker = User.objects.create_user(
            username='worker',
            email='worker@demo.com',
            password='demo123',
            first_name='Jane',
            last_name='Smith',
            phone='(555) 987-6543',
            role=worker_role
        )
        print("Created worker user: worker/demo123")

def create_services():
    """Create cleaning services"""
    services_data = [
        {
            'name': 'Standard Cleaning',
            'description': 'Regular house cleaning service including dusting, vacuuming, and basic sanitization.',
            'base_price': 50.00,
            'price_per_room': 15.00,
            'price_per_sqft': 0.75
        },
        {
            'name': 'Deep Cleaning',
            'description': 'Comprehensive cleaning service including detailed scrubbing, appliance cleaning, and thorough sanitization.',
            'base_price': 120.00,
            'price_per_room': 25.00,
            'price_per_sqft': 1.25
        },
        {
            'name': 'Move-in/Move-out Cleaning',
            'description': 'Complete cleaning service for moving situations, ensuring the space is spotless.',
            'base_price': 200.00,
            'price_per_room': 35.00,
            'price_per_sqft': 1.50
        }
    ]
    
    for service_data in services_data:
        service, created = Service.objects.get_or_create(
            name=service_data['name'],
            defaults=service_data
        )
        if created:
            print(f"Created service: {service.name}")

def create_additional_services():
    """Create additional services"""
    additional_services_data = [
        {
            'name': 'Carpet Cleaning',
            'description': 'Professional carpet deep cleaning and stain removal.',
            'price': 30.00
        },
        {
            'name': 'Window Washing',
            'description': 'Interior and exterior window cleaning.',
            'price': 25.00
        },
        {
            'name': 'Oven Cleaning',
            'description': 'Deep cleaning of oven interior and exterior.',
            'price': 40.00
        },
        {
            'name': 'Ironing Service',
            'description': 'Professional ironing and pressing of clothes.',
            'price': 20.00
        },
        {
            'name': 'Refrigerator Cleaning',
            'description': 'Complete cleaning of refrigerator inside and out.',
            'price': 35.00
        }
    ]
    
    for service_data in additional_services_data:
        service, created = AdditionalService.objects.get_or_create(
            name=service_data['name'],
            defaults=service_data
        )
        if created:
            print(f"Created additional service: {service.name}")

def create_pricing_rules():
    """Create pricing rules"""
    if not PricingRule.objects.exists():
        pricing_rule = PricingRule.objects.create(
            name='Standard Pricing',
            price_per_room=15.00,
            price_per_sqft=0.75,
            rush_multiplier=1.5,
            deep_cleaning_multiplier=1.8
        )
        print("Created pricing rule: Standard Pricing")

def create_demo_bookings():
    """Create demo bookings for the demo customer"""
    from datetime import date, timedelta
    from apps.bookings.models import Booking
    from apps.accounts.models import Address
    from apps.bookings.models import Service, AdditionalService
    User = get_user_model()

    customer = User.objects.filter(username='customer').first()
    worker = User.objects.filter(username='worker').first()
    service = Service.objects.first()
    address = Address.objects.filter(user=customer).first()
    additional_services = list(AdditionalService.objects.all()[:2])

    if not customer or not service or not address:
        print("Skipping demo booking creation: missing customer, service, or address.")
        return

    if not Booking.objects.filter(customer=customer).exists():
        booking = Booking.objects.create(
            customer=customer,
            worker=worker,
            service=service,
            house_area=1200,
            number_of_rooms=3,
            service_address=address,
            scheduled_date=date.today() + timedelta(days=7),
            special_instructions="Please focus on the kitchen and living room.",
            status='confirmed',
            total_price=service.base_price + service.price_per_room * 3 + service.price_per_sqft * 1200
        )
        if additional_services:
            booking.additional_services.set(additional_services)
        print(f"Created demo booking for customer: {customer.username}")

def main():
    """Main setup function"""
    print("Setting up SmartClean demo data...")
    
    try:
        create_roles()
        create_demo_users()
        create_services()
        create_additional_services()
        create_pricing_rules()
        create_demo_bookings()
        
        print("\n✅ Demo data setup completed successfully!")
        print("\nDemo Accounts:")
        print("Admin: admin/admin123")
        print("Customer: customer/demo123")
        print("Worker: worker/demo123")
        print("\nThe customer account has a default address set up for testing bookings.")
        
    except Exception as e:
        print(f"❌ Error setting up demo data: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()