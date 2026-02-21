from django import forms
from .models import Payment

class PaymentForm(forms.ModelForm):
    PAYMENT_METHODS = (
        ('razorpay', 'Razorpay'),
        ('credit_card', 'Credit Card'),
    )
    
    payment_method = forms.ChoiceField(
        choices=PAYMENT_METHODS,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        initial='razorpay'
    )
    
    # Credit Card Fields
    card_number = forms.CharField(
        max_length=19,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '1234 5678 9012 3456',
            'maxlength': '19'
        })
    )
    
    card_holder_name = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'John Doe'
        })
    )
    
    expiry = forms.CharField(
        max_length=5,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'MM/YY',
            'maxlength': '5'
        })
    )
    
    cvv = forms.CharField(
        max_length=4,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '123',
            'maxlength': '4'
        })
    )
    
    class Meta:
        model = Payment
        fields = ['payment_method']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
    def clean(self):
        cleaned_data = super().clean()
        payment_method = cleaned_data.get('payment_method')
        
        if payment_method == 'credit_card':
            # Validate credit card fields
            card_number = cleaned_data.get('card_number')
            card_holder_name = cleaned_data.get('card_holder_name')
            expiry = cleaned_data.get('expiry')
            cvv = cleaned_data.get('cvv')
            
            if not card_number:
                raise forms.ValidationError("Card number is required for credit card payment.")
            if not card_holder_name:
                raise forms.ValidationError("Card holder name is required for credit card payment.")
            if not expiry:
                raise forms.ValidationError("Expiry is required for credit card payment.")
            if not cvv:
                raise forms.ValidationError("CVV is required for credit card payment.")
            
            # Remove spaces from card number for validation
            card_number_clean = card_number.replace(' ', '')
            if not card_number_clean.isdigit() or len(card_number_clean) != 16:
                raise forms.ValidationError("Please enter a valid 16-digit card number.")
            
            if not cvv.isdigit() or len(cvv) < 3:
                raise forms.ValidationError("Please enter a valid CVV.")
            
            # Validate expiry format MM/YY and not in the past
            import re
            from datetime import datetime
            if not re.match(r'^(0[1-9]|1[0-2])\/\d{2}$', expiry):
                raise forms.ValidationError("Expiry must be in MM/YY format.")
            month, year = expiry.split('/')
            now = datetime.now()
            exp_month = int(month)
            exp_year = int('20' + year)
            if exp_year < now.year or (exp_year == now.year and exp_month < now.month):
                raise forms.ValidationError("Card expiry date cannot be in the past.")
        
        return cleaned_data