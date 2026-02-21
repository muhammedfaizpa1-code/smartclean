from django.test import TestCase
from .models import PricingRule, SystemConfiguration

class CoreModelTest(TestCase):
    def test_pricing_rule_creation(self):
        rule = PricingRule.objects.create(
            name='Standard',
            price_per_room=15.00,
            price_per_sqft=0.75
        )
        self.assertEqual(rule.name, 'Standard')
        self.assertEqual(rule.price_per_room, 15.00)
    
    def test_system_configuration(self):
        config = SystemConfiguration.objects.create(
            key='site_name',
            value='SmartClean',
            description='Website name'
        )
        self.assertEqual(config.key, 'site_name')
        self.assertEqual(config.value, 'SmartClean')