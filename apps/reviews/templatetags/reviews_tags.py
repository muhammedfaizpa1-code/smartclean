from django import template
from django.db.models import Avg
from apps.reviews.models import Review

register = template.Library()

@register.simple_tag
def get_worker_rating(worker):
    """Get the average rating for a worker"""
    if not worker or worker.user_type != 'worker':
        return None
    
    reviews = Review.objects.filter(worker=worker)
    if reviews.exists():
        avg_rating = reviews.aggregate(avg_rating=Avg('rating'))['avg_rating']
        return round(avg_rating, 1) if avg_rating else None
    
    return None

@register.simple_tag
def get_worker_review_count(worker):
    """Get the total number of reviews for a worker"""
    if not worker or worker.user_type != 'worker':
        return 0
    
    return Review.objects.filter(worker=worker).count()