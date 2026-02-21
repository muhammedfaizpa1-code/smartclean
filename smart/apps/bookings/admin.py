from django.contrib import admin
from .models import Service, AdditionalService, Booking

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'base_price', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)

@admin.register(AdditionalService)
class AdditionalServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'worker', 'service', 'status', 'scheduled_date', 'total_price')
    list_filter = ('status', 'scheduled_date')
    search_fields = ('customer__username', 'worker__username', 'service__name')
    date_hierarchy = 'scheduled_date'
    readonly_fields = ('total_price', 'created_at', 'updated_at')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('customer', 'worker', 'service', 'status')
        }),
        ('Service Details', {
            'fields': ('house_area', 'number_of_rooms', 'number_of_bathrooms')
        }),
        ('Scheduling', {
            'fields': ('scheduled_date',)
        }),
        ('Address & Instructions', {
            'fields': ('service_address', 'special_instructions')
        }),
        ('Additional Services', {
            'fields': ('additional_services',)
        }),
        ('Pricing', {
            'fields': ('total_price',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )