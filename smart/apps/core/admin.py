from django.contrib import admin
from .models import PricingRule, SystemConfiguration

@admin.register(PricingRule)
class PricingRuleAdmin(admin.ModelAdmin):
    list_display = ('name', 'price_per_room', 'price_per_sqft', 'rush_multiplier', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)

@admin.register(SystemConfiguration)
class SystemConfigurationAdmin(admin.ModelAdmin):
    list_display = ('key', 'value', 'description')
    search_fields = ('key', 'description')