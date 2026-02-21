from django.db import models
from django.contrib.auth import get_user_model
from apps.bookings.models import Booking
import uuid

User = get_user_model()

class Payment(models.Model):
    PAYMENT_METHODS = (
        ('razorpay', 'Razorpay'),
        ('credit_card', 'Credit Card'),
        ('cash', 'Cash'),
    )
    
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    )
    
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='payments')
    customer = models.ForeignKey(User, on_delete=models.CASCADE)
    
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    transaction_id = models.CharField(max_length=100, unique=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_date = models.DateTimeField(auto_now_add=True)
    
    # Razorpay specific fields (only keep essential ones)
    razorpay_payment_id = models.CharField(max_length=100, blank=True, null=True)
    
    # Credit card specific fields (simplified)
    card_last_four = models.CharField(max_length=4, blank=True, null=True)
    
    class Meta:
        db_table = 'payments_payment'
    
    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = f"TXN{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Payment for Booking #{self.booking.id} - ${self.amount}"

class Invoice(models.Model):
    payment = models.OneToOneField(Payment, on_delete=models.CASCADE, related_name='invoice')
    invoice_number = models.CharField(max_length=50, unique=True)
    issued_date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'payments_invoice'
    
    def save(self, *args, **kwargs):
        if not self.invoice_number:
            self.invoice_number = f"INV{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Invoice #{self.invoice_number}"