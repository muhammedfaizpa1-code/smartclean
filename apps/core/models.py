from django.db import models

class PricingRule(models.Model):
    name = models.CharField(max_length=100)
    price_per_room = models.DecimalField(max_digits=10, decimal_places=2)
    price_per_sqft = models.DecimalField(max_digits=10, decimal_places=2)
    rush_multiplier = models.DecimalField(max_digits=5, decimal_places=2, default=1.5)
    deep_cleaning_multiplier = models.DecimalField(max_digits=5, decimal_places=2, default=1.8)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.name

class SystemConfiguration(models.Model):
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField()
    description = models.TextField(blank=True)
    
    def __str__(self):
        return self.key