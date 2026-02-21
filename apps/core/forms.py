from django import forms
from .models import PricingRule

class PricingRuleForm(forms.ModelForm):
    class Meta:
        model = PricingRule
        fields = ['name', 'price_per_room', 'price_per_sqft', 'rush_multiplier', 'deep_cleaning_multiplier']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'price_per_room': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'price_per_sqft': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'rush_multiplier': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'deep_cleaning_multiplier': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }