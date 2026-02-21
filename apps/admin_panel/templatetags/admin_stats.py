from django import template
from django.db.models import Count, Sum, Avg
from django.utils import timezone
from datetime import timedelta
from apps.bookings.models import Booking
from apps.payments.models import Payment
from apps.accounts.models import User

register = template.Library()

@register.simple_tag
def get_total_bookings():
    """Get total number of bookings excluding pending creation"""
    return Booking.objects.exclude(status='pending_creation').count()

@register.simple_tag
def get_pending_bookings():
    """Get number of pending bookings"""
    return Booking.objects.filter(status='pending').count()

@register.simple_tag
def get_monthly_revenue():
    """Get revenue for the current month"""
    now = timezone.now()
    month_ago = now.date() - timedelta(days=30)
    revenue = Payment.objects.filter(
        status='completed',
        payment_date__date__gte=month_ago
    ).aggregate(total=Sum('amount'))['total']
    return revenue or 0

@register.simple_tag
def get_total_customers():
    """Get total number of customers"""
    return User.objects.filter(role__name='customer').count()

@register.simple_tag
def get_total_workers():
    """Get total number of workers"""
    return User.objects.filter(role__name='worker').count()

@register.simple_tag
def get_today_bookings():
    """Get today's bookings count"""
    today = timezone.now().date()
    return Booking.objects.filter(
        created_at__date=today
    ).exclude(status='pending_creation').count()