from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()

class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('booking_created', 'Booking Created'),
        ('booking_confirmed', 'Booking Confirmed'),
        ('booking_assigned', 'Booking Assigned'),
        ('booking_completed', 'Booking Completed'),
        ('booking_cancelled', 'Booking Cancelled'),
        ('payment_received', 'Payment Received'),
        ('payment_failed', 'Payment Failed'),
        ('review_received', 'Review Received'),
        ('system_message', 'System Message'),
    )
    
    PRIORITY_CHOICES = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    )
    
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    
    # Optional related objects
    booking = models.ForeignKey('bookings.Booking', on_delete=models.CASCADE, null=True, blank=True)
    payment = models.ForeignKey('payments.Payment', on_delete=models.CASCADE, null=True, blank=True)
    
    # Status fields
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'notifications_notification'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
            models.Index(fields=['created_at']),
            models.Index(fields=['notification_type']),
        ]
    
    def mark_as_read(self):
        """Mark notification as read"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
    
    def get_icon(self):
        """Get icon class for notification type"""
        icons = {
            'booking_created': 'fas fa-plus-circle text-primary',
            'booking_confirmed': 'fas fa-check-circle text-success',
            'booking_assigned': 'fas fa-user-check text-info',
            'booking_completed': 'fas fa-check-double text-success',
            'booking_cancelled': 'fas fa-times-circle text-danger',
            'payment_received': 'fas fa-credit-card text-success',
            'payment_failed': 'fas fa-exclamation-triangle text-warning',
            'review_received': 'fas fa-star text-warning',
            'system_message': 'fas fa-info-circle text-info',
        }
        return icons.get(self.notification_type, 'fas fa-bell text-secondary')
    
    def get_url(self):
        """Get URL for notification action"""
        if self.booking:
            return f'/bookings/{self.booking.id}/'
        elif self.payment:
            return f'/payments/success/{self.payment.id}/'
        return '/accounts/dashboard/'
    
    @classmethod
    def create_notification(cls, recipient, title, message, notification_type, priority='medium', booking=None, payment=None):
        """Helper method to create notifications"""
        return cls.objects.create(
            recipient=recipient,
            title=title,
            message=message,
            notification_type=notification_type,
            priority=priority,
            booking=booking,
            payment=payment
        )
    
    def __str__(self):
        return f"{self.title} - {self.recipient.username}"