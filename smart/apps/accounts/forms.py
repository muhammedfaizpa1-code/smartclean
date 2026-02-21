from django import forms
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm
from .models import User, Role, Address

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=15, required=False)
    
    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2', 'phone')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

class CustomerSignUpForm(CustomUserCreationForm):
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    
    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'phone', 'password1', 'password2')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})
        
        # Add placeholders
        self.fields['username'].widget.attrs.update({'placeholder': 'Choose a username'})
        self.fields['first_name'].widget.attrs.update({'placeholder': 'Your first name'})
        self.fields['last_name'].widget.attrs.update({'placeholder': 'Your last name'})
        self.fields['email'].widget.attrs.update({'placeholder': 'your.email@example.com'})
        self.fields['phone'].widget.attrs.update({'placeholder': '(555) 123-4567'})
    
    def save(self, commit=True):
        user = super().save(commit=False)
        # Get or create customer role
        customer_role, created = Role.objects.get_or_create(name='customer')
        user.role = customer_role
        if commit:
            user.save()
        return user

class WorkerSignUpForm(CustomUserCreationForm):
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    profile_image = forms.ImageField(required=False, help_text='Upload a professional profile photo')
    
    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'phone', 
                 'profile_image', 'password1', 'password2')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if field.widget.__class__.__name__ != 'ClearableFileInput':
                field.widget.attrs.update({'class': 'form-control'})
        
        # Special styling for file input
        self.fields['profile_image'].widget.attrs.update({
            'class': 'form-control profile-image-input',
            'accept': 'image/*'
        })
        
        # Add placeholders
        self.fields['username'].widget.attrs.update({'placeholder': 'Choose a username'})
        self.fields['first_name'].widget.attrs.update({'placeholder': 'Your first name'})
        self.fields['last_name'].widget.attrs.update({'placeholder': 'Your last name'})
        self.fields['email'].widget.attrs.update({'placeholder': 'your.email@example.com'})
        self.fields['phone'].widget.attrs.update({'placeholder': '(555) 123-4567'})
    
    def save(self, commit=True):
        user = super().save(commit=False)
        # Get or create worker role
        worker_role, created = Role.objects.get_or_create(name='worker')
        user.role = worker_role
        if commit:
            user.save()
        return user

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone', 'profile_image']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'profile_image': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }

class CustomPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})
        
        # Add placeholders and help text
        self.fields['old_password'].widget.attrs.update({
            'placeholder': 'Enter your current password'
        })
        self.fields['new_password1'].widget.attrs.update({
            'placeholder': 'Enter your new password'
        })
        self.fields['new_password2'].widget.attrs.update({
            'placeholder': 'Confirm your new password'
        })

class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = ['label', 'street_address', 'apartment_number', 'city', 'state', 
                 'postal_code', 'country', 'is_default']
        widgets = {
            'label': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Home, Office'}),
            'street_address': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '123 Main Street'}),
            'apartment_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apt 4B (optional)'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'}),
            'state': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'State'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '12345'}),
            'country': forms.TextInput(attrs={'class': 'form-control'}),
            'is_default': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # If user has no addresses, make this one default
        if self.user and not self.user.addresses.exists():
            self.fields['is_default'].initial = True
            self.fields['is_default'].widget.attrs['disabled'] = True
    
    def save(self, commit=True):
        address = super().save(commit=False)
        if self.user:
            address.user = self.user
        if commit:
            address.save()
        return address