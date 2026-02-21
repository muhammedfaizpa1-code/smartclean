from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

class Role(models.Model):
    name = models.CharField(max_length=50, unique=True, db_index=True)
    
    class Meta:
        db_table = 'accounts_role'
    
    def __str__(self):
        return self.name

class UserManager(BaseUserManager):
    def create_user(self, username, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        if not username:
            raise ValueError('The Username field must be set')
        
        email = self.normalize_email(email)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, username, email, password=None, **extra_fields):
        extra_fields.setdefault('is_active', True)
        
        # Get or create admin role
        admin_role, created = Role.objects.get_or_create(
            name='admin'
        )
        extra_fields.setdefault('role', admin_role)
        
        return self.create_user(username, email, password, **extra_fields)

class User(AbstractBaseUser, PermissionsMixin):
    username = models.CharField(max_length=100, unique=True, db_index=True)
    email = models.EmailField(max_length=150, unique=True, db_index=True)
    first_name = models.CharField(max_length=30, blank=True)
    last_name = models.CharField(max_length=30, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    profile_image = models.ImageField(upload_to='profiles/', blank=True, null=True)
    
    role = models.ForeignKey(Role, on_delete=models.PROTECT, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    date_joined = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    objects = UserManager()
    
    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']
    
    class Meta:
        db_table = 'accounts_user'
        indexes = [
            models.Index(fields=['username']),
            models.Index(fields=['email']),
            models.Index(fields=['role']),
        ]
    
    @property
    def is_staff(self):
        """Admin users can access Django admin"""
        return self.role and self.role.name == 'admin'
    
    @property
    def is_superuser(self):
        """Admin users have superuser privileges"""
        return self.role and self.role.name == 'admin'
    
    @property
    def user_type(self):
        """Backward compatibility property"""
        return self.role.name if self.role else 'customer'
    
    @property
    def default_address(self):
        """Get user's default address"""
        return self.addresses.filter(is_default=True).first()
    
    def get_full_name(self):
        """Return the full name of the user"""
        return f"{self.first_name} {self.last_name}".strip() or self.username
    
    def has_perm(self, perm, obj=None):
        """Admin users have all permissions"""
        return self.is_active and self.role and self.role.name == 'admin'
    
    def has_module_perms(self, app_label):
        """Admin users have permissions to all modules"""
        return self.is_active and self.role and self.role.name == 'admin'
    
    def __str__(self):
        return f"{self.username} ({self.role.name if self.role else 'No Role'})"

class Address(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    label = models.CharField(max_length=50, help_text="e.g., Home, Office, Apartment")
    street_address = models.CharField(max_length=255)
    apartment_number = models.CharField(max_length=20, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100, default='United States')
    is_default = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'accounts_address'
        ordering = ['-is_default', '-created_at']
        indexes = [
            models.Index(fields=['user', 'is_default']),
        ]
    
    def save(self, *args, **kwargs):
        # If this address is being set as default, unset all other default addresses for this user
        if self.is_default:
            Address.objects.filter(user=self.user, is_default=True).update(is_default=False)
        
        # If this is the user's first address, make it default
        if not self.pk and not Address.objects.filter(user=self.user).exists():
            self.is_default = True
            
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.label} - {self.street_address}, {self.city}, {self.state}"
    
    @property
    def full_address(self):
        """Return formatted full address"""
        address_parts = [self.street_address]
        if self.apartment_number:
            address_parts.append(f"Apt {self.apartment_number}")
        address_parts.extend([self.city, self.state, self.postal_code])
        return ", ".join(address_parts)