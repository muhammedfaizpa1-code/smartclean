from django.contrib import admin
from .models import Payment, Invoice

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('booking', 'customer', 'amount', 'payment_method', 'status', 'payment_date')
    list_filter = ('payment_method', 'status', 'payment_date')
    search_fields = ('booking__id', 'customer__username', 'transaction_id')
    readonly_fields = ('transaction_id', 'payment_date')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('booking', 'customer', 'amount', 'payment_method', 'status')
        }),
        ('Transaction Details', {
            'fields': ('transaction_id', 'payment_date')
        }),
        ('Payment Gateway Details', {
            'fields': ('razorpay_payment_id', 'card_last_four'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'payment', 'issued_date')
    search_fields = ('invoice_number', 'payment__booking__id')
    readonly_fields = ('invoice_number', 'issued_date')