from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import datetime, date, timedelta
from .models import Booking, Service, AdditionalService
from apps.accounts.models import Address

class BookingForm(forms.ModelForm):
    additional_services = forms.ModelMultipleChoiceField(
        queryset=AdditionalService.objects.filter(is_active=True),
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        required=False,
        help_text="Select any additional services you need"
    )
    
    class Meta:
        model = Booking
        fields = [
            'service', 'house_area', 'number_of_rooms', 
            'service_address', 'scheduled_date', 'special_instructions'
        ]
        widgets = {
            'service': forms.Select(attrs={'class': 'form-control'}),
            'house_area': forms.NumberInput(attrs={
                'class': 'form-control', 
                'step': '0.01',
                'min': '100',
                'max': '10000',
                'placeholder': 'e.g., 1200'
            }),
            'number_of_rooms': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'max': '20',
                'placeholder': 'e.g., 3'
            }),
            'service_address': forms.Select(attrs={'class': 'form-control'}),
            'scheduled_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'special_instructions': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Any special instructions, access codes, or specific requirements...'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Filter active services
        self.fields['service'].queryset = Service.objects.filter(is_active=True)
        
        # Filter addresses for the current user
        if self.user:
            self.fields['service_address'].queryset = Address.objects.filter(user=self.user)
            self.fields['service_address'].empty_label = "Select an address"
        else:
            self.fields['service_address'].queryset = Address.objects.none()
        
        # Set minimum date to today
        self.fields['scheduled_date'].widget.attrs['min'] = timezone.now().date().isoformat()
        
        # Add help text
        self.fields['house_area'].help_text = "Total square footage to be cleaned"
        self.fields['number_of_rooms'].help_text = "Bedrooms, living rooms, dining rooms, etc."
    
    def clean_scheduled_date(self):
        date = self.cleaned_data['scheduled_date']
        if date < timezone.now().date():
            raise ValidationError("Scheduled date cannot be in the past.")
        
        # Check if it's too far in the future (e.g., 6 months)
        max_date = timezone.now().date() + timedelta(days=180)
        if date > max_date:
            raise ValidationError("Scheduled date cannot be more than 6 months in the future.")
        
        return date

class BookingUpdateForm(forms.ModelForm):
    """Form for updating booking status and worker assignment"""
    class Meta:
        model = Booking
        fields = ['status', 'worker']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-control'}),
            'worker': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Filter workers for assignment
        from apps.accounts.models import Role
        worker_role = Role.objects.filter(name='worker').first()
        if worker_role:
            self.fields['worker'].queryset = worker_role.user_set.filter(is_active=True)
        else:
            self.fields['worker'].queryset = self.fields['worker'].queryset.none()
        
        # Limit status choices based on current status and user role
        if self.instance and self.instance.pk:
            current_status = self.instance.status
            if self.user and hasattr(self.user, 'user_type'):
                if self.user.user_type == 'worker':
                    # Workers can only update certain statuses
                    if current_status == 'confirmed':
                        choices = [('confirmed', 'Confirmed'), ('in_progress', 'In Progress')]
                    elif current_status == 'in_progress':
                        choices = [('in_progress', 'In Progress'), ('completed', 'Completed')]
                    else:
                        choices = [(current_status, self.instance.get_status_display())]
                    self.fields['status'].choices = choices
                    
                    # Workers cannot assign other workers
                    self.fields['worker'].widget = forms.HiddenInput()

class BookingRescheduleForm(forms.ModelForm):
    """Form for rescheduling bookings"""
    reason = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Please provide a reason for rescheduling...'
        }),
        help_text="Explain why you need to reschedule this booking"
    )
    
    class Meta:
        model = Booking
        fields = ['scheduled_date', 'reason']
        widgets = {
            'scheduled_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set minimum date to today
        self.fields['scheduled_date'].widget.attrs['min'] = timezone.now().date().isoformat()
    
    def clean_scheduled_date(self):
        date = self.cleaned_data['scheduled_date']
        if date < timezone.now().date():
            raise ValidationError("New scheduled date cannot be in the past.")
        return date

class BookingCancelForm(forms.Form):
    """Form for cancelling bookings"""
    reason = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Please provide a reason for cancellation...'
        }),
        help_text="Explain why you need to cancel this booking"
    )
    
    confirm = forms.BooleanField(
        required=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label="I confirm that I want to cancel this booking"
    )

class AdditionalServiceForm(forms.ModelForm):
    class Meta:
        model = AdditionalService
        fields = ['name', 'description', 'price', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'is_active': forms.Select(choices=[(True, 'Active'), (False, 'Inactive')], attrs={'class': 'form-control'}),
        }