from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('process/<int:booking_id>/', views.ProcessPaymentView.as_view(), name='process'),
    path('process-session/', views.ProcessSessionPaymentView.as_view(), name='process_session'),
    path('success/<int:payment_id>/', views.PaymentSuccessView.as_view(), name='success'),
    path('invoice/<int:payment_id>/', views.InvoiceView.as_view(), name='invoice'),
    path('history/', views.PaymentHistoryView.as_view(), name='history'),
    path('razorpay/callback/', views.razorpay_callback, name='razorpay_callback'),
]