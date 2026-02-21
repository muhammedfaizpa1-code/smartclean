from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User

# Remove the signal since we no longer have separate profile models