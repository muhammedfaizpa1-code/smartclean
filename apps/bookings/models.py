from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal

User = get_user_model()

class Service(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    base_price = models.DecimalField(max_digits=10, decimal_places=2)
    price_per_room = models.DecimalField(max_digits=10, decimal_places=2, default=15.00)
    price_per_sqft = models.DecimalField(max_digits=10, decimal_places=2, default=0.75)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name

class AdditionalService(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} (+${self.price})"

class Booking(models.Model):
    STATUS_CHOICES = (
        ('pending_creation', 'Pending Creation'),  # New status for session-stored bookings
        ('pending_payment', 'Pending Payment'),
        ('pending', 'Pending Approval'),
        ('confirmed', 'Confirmed'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )
    
    # Basic Information
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    worker = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_bookings')
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    additional_services = models.ManyToManyField(AdditionalService, blank=True)
    
    # Service Details
    house_area = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        validators=[MinValueValidator(100), MaxValueValidator(10000)],
        help_text="Square footage of the area to be cleaned"
    )
    number_of_rooms = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(20)],
        help_text="Number of rooms to be cleaned"
    )
    
    # Address Information - Using Foreign Key to Address model
    service_address = models.ForeignKey(
        'accounts.Address', 
        on_delete=models.CASCADE,
        help_text="Address where service will be performed"
    )
    
    # Scheduling
    scheduled_date = models.DateField()
    
    # Pricing
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    booking_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="40% of total price for booking")
    remaining_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="60% remaining amount")
    
    # Status and Notes
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending_creation')
    special_instructions = models.TextField(
        blank=True,
        help_text="Any special instructions or requirements"
    )
    
    # Timestamps
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['customer', 'status']),
            models.Index(fields=['worker', 'scheduled_date']),
            models.Index(fields=['status', 'scheduled_date']),
        ]
    
    def calculate_total_price(self):
        """Calculate total price based on service, rooms, and area"""
        if self.service:
            # Convert all values to Decimal to avoid float/Decimal mixing
            base = (
                self.service.price_per_room * Decimal(str(self.number_of_rooms)) +
                self.service.price_per_sqft * Decimal(str(self.house_area))
            )
            
            # Add additional services (only if the booking has been saved)
            additional_price = Decimal('0.00')
            if self.pk:  # Only calculate if booking has been saved
                additional_price = sum(service.price for service in self.additional_services.all())
            
            total = base + additional_price
            return total
        return Decimal('0.00')
    
    def calculate_booking_amount(self):
        """Calculate 40% of total price for booking"""
        total = self.calculate_total_price()
        return total * Decimal('0.40')  # 40% of total
    
    def calculate_remaining_amount(self):
        """Calculate 60% remaining amount"""
        total = self.calculate_total_price()
        return total * Decimal('0.60')  # 60% remaining
    
    def save(self, *args, **kwargs):
        # Calculate pricing
        self.total_price = self.calculate_total_price()
        self.booking_amount = self.calculate_booking_amount()
        self.remaining_amount = self.calculate_remaining_amount()
        super().save(*args, **kwargs)
    
    def recalculate_price(self):
        """Recalculate price including additional services after booking is saved"""
        if self.pk:  # Only if booking has been saved
            self.total_price = self.calculate_total_price()
            self.booking_amount = self.calculate_booking_amount()
            self.remaining_amount = self.calculate_remaining_amount()
            self.save()
    
    @property
    def is_upcoming(self):
        """Check if booking is upcoming"""
        return self.scheduled_date >= timezone.now().date()
    
    @property
    def can_be_cancelled(self):
        """Check if booking can be cancelled"""
        return self.status in ['pending_payment', 'pending', 'confirmed']
    
    @property
    def can_be_rescheduled(self):
        """Check if booking can be rescheduled"""
        return self.status in ['pending', 'confirmed'] and self.is_upcoming
    
    @property
    def needs_payment(self):
        """Check if booking needs payment"""
        return self.status == 'pending_payment'
    
    @classmethod
    def create_from_session(cls, session_data, user):
        """Create booking from session data after successful payment"""
        from apps.accounts.models import Address
        from datetime import datetime
        
        try:
            # Get related objects
            service = Service.objects.get(id=session_data['service_id'])
            address = Address.objects.get(id=session_data['service_address_id'], user=user)
            
            # Create booking
            booking = cls.objects.create(
                customer=user,
                service=service,
                house_area=Decimal(session_data['house_area']),
                number_of_rooms=session_data['number_of_rooms'],
                service_address=address,
                scheduled_date=datetime.fromisoformat(session_data['scheduled_date']).date(),
                special_instructions=session_data.get('special_instructions', ''),
                status='pending_payment'  # Set to pending_payment after creation
            )
            
            # Add additional services if any
            if session_data.get('additional_services'):
                additional_service_ids = [
                    int(id_str) for id_str in session_data['additional_services'] 
                    if id_str.isdigit()
                ]
                additional_services = AdditionalService.objects.filter(
                    id__in=additional_service_ids,
                    is_active=True
                )
                booking.additional_services.set(additional_services)
            
            # Recalculate pricing with additional services
            booking.recalculate_price()
            
            return booking
            
        except Exception as e:
            raise Exception(f"Error creating booking from session: {str(e)}")
    
    def __str__(self):
        return f"Booking #{self.id} - {self.customer.username} - {self.service.name}"