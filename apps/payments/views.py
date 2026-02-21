from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView, TemplateView, ListView
from django.urls import reverse_lazy
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils.decorators import method_decorator
from django.conf import settings
from django.db import transaction
import json
import uuid
import random
from decimal import Decimal
from .models import Payment, Invoice
from .forms import PaymentForm
from apps.bookings.models import Booking, Service, AdditionalService
from django.db import models

# Initialize Razorpay client
try:
    import razorpay
    razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    
    # Check if we have valid test keys
    if settings.RAZORPAY_KEY_ID.startswith('rzp_test_') and len(settings.RAZORPAY_KEY_ID) > 20:
        razorpay_available = True
        razorpay_error = None
    else:
        razorpay_available = False
        razorpay_error = "Please configure your Razorpay test keys in the .env file"
        
except ImportError:
    razorpay_client = None
    razorpay_available = False
    razorpay_error = "Razorpay library not installed. Run: pip install razorpay"
except Exception as e:
    razorpay_client = None
    razorpay_available = False
    razorpay_error = f"Razorpay configuration error: {str(e)}"

class ProcessSessionPaymentView(LoginRequiredMixin, TemplateView):
    template_name = 'payments/process_session.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get booking data from session
        booking_data = self.request.session.get('pending_booking')
        if not booking_data:
            messages.error(self.request, 'No pending booking found. Please create a new booking.')
            return redirect('bookings:create')
        
        # Calculate pricing from session data
        try:
            service = Service.objects.get(id=booking_data['service_id'])
            
            # Calculate base price
            base_price = (
                service.price_per_room * Decimal(str(booking_data['number_of_rooms'])) +
                service.price_per_sqft * Decimal(str(booking_data['house_area']))
            )
            
            # Remove cleaning type multiplier logic
            # if booking_data['cleaning_type'] == 'deep':
            #     base_price *= Decimal('1.8')
            # elif booking_data['cleaning_type'] == 'move_in_out':
            #     base_price *= Decimal('2.0')
            
            # Calculate additional services price
            additional_price = Decimal('0.00')
            additional_services_list = []
            if booking_data.get('additional_services'):
                additional_service_ids = [
                    int(id_str) for id_str in booking_data['additional_services'] 
                    if id_str.isdigit()
                ]
                additional_services_obj = AdditionalService.objects.filter(
                    id__in=additional_service_ids,
                    is_active=True
                )
                for service_obj in additional_services_obj:
                    additional_price += service_obj.price
                    additional_services_list.append(service_obj)
            
            # Calculate totals
            total_price = base_price + additional_price
            booking_amount = total_price * Decimal('0.40')  # 40% advance
            remaining_amount = total_price * Decimal('0.60')  # 60% remaining
            
            # Add calculated data to context
            context.update({
                'booking_data': booking_data,
                'service': service,
                'additional_services_list': additional_services_list,
                'base_price': base_price,
                'additional_price': additional_price,
                'total_price': total_price,
                'booking_amount': booking_amount,
                'remaining_amount': remaining_amount,
                'payment_amount': booking_amount,
            })
            
        except Exception as e:
            messages.error(self.request, f'Error calculating pricing: {str(e)}')
            return redirect('bookings:create')
        
        context['form'] = PaymentForm()
        
        # Set Razorpay availability
        context['razorpay_available'] = razorpay_available
        context['razorpay_error'] = razorpay_error
        
        # Create Razorpay order if available
        if razorpay_available and razorpay_client:
            try:
                # Convert amount to paise (Razorpay expects amount in smallest currency unit)
                amount_in_paise = int(float(booking_amount) * 100)
                
                razorpay_order = razorpay_client.order.create({
                    'amount': amount_in_paise,
                    'currency': 'INR',
                    'receipt': f'session_booking_{uuid.uuid4().hex[:8]}',
                    'payment_capture': 1
                })
                
                context['razorpay_order_id'] = razorpay_order['id']
                context['razorpay_key'] = settings.RAZORPAY_KEY_ID
                context['amount_in_paise'] = amount_in_paise
                
            except Exception as e:
                context['razorpay_order_id'] = None
                context['razorpay_available'] = False
                context['razorpay_error'] = f"Error creating Razorpay order: {str(e)}"
        else:
            context['razorpay_order_id'] = None
        
        return context
    
    def post(self, request, *args, **kwargs):
        # Get booking data from session
        booking_data = request.session.get('pending_booking')
        if not booking_data:
            messages.error(request, 'No pending booking found. Please create a new booking.')
            return redirect('bookings:create')
        
        form = PaymentForm(request.POST)
        
        if form.is_valid():
            payment_method = form.cleaned_data['payment_method']
            
            if payment_method == 'credit_card':
                return self.process_credit_card_payment(request, booking_data, form)
            elif payment_method == 'razorpay':
                # Razorpay payment will be handled by JavaScript callback
                messages.info(request, 'Please complete the Razorpay payment.')
                return self.get(request, *args, **kwargs)
        
        context = self.get_context_data(**kwargs)
        context['form'] = form
        return self.render_to_response(context)
    
    def process_credit_card_payment(self, request, booking_data, form):
        """Process dummy credit card payment and create booking"""
        try:
            with transaction.atomic():
                # Create booking from session data
                booking = Booking.create_from_session(booking_data, request.user)
                
                # Create payment record with booking amount (40% of total)
                payment = Payment.objects.create(
                    booking=booking,
                    customer=request.user,
                    amount=booking.booking_amount,  # Pay only 40% of total
                    payment_method='credit_card',
                    card_last_four=form.cleaned_data['card_number'][-4:] if form.cleaned_data.get('card_number') else None,
                )
                
                # Simulate payment processing (90% success rate for demo)
                if random.choice([True] * 9 + [False]):
                    payment.status = 'completed'
                    # Only update booking status after successful payment
                    booking.status = 'pending'  # Changed from confirmed to pending for admin approval
                    booking.save()
                    
                    # Create invoice
                    Invoice.objects.create(payment=payment)
                    
                    # Clear session data after successful payment
                    if 'pending_booking' in request.session:
                        del request.session['pending_booking']
                    
                    messages.success(request, f'Advance payment of ₹{booking.booking_amount} processed successfully! Your booking is now confirmed. Remaining ₹{booking.remaining_amount} will be paid after service completion.')
                else:
                    payment.status = 'failed'
                    # Delete the booking if payment failed
                    booking.delete()
                    messages.error(request, 'Credit card payment failed. Please try again.')
                
                payment.save()
                return redirect('payments:success', payment_id=payment.id)
                
        except Exception as e:
            messages.error(request, f'Error processing payment: {str(e)}')
            return redirect('payments:process_session')

class ProcessPaymentView(LoginRequiredMixin, TemplateView):
    template_name = 'payments/process.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        booking_id = self.kwargs['booking_id']
        booking = get_object_or_404(Booking, id=booking_id, customer=self.request.user)
        
        # Check if booking needs payment
        if booking.status != 'pending_payment':
            if booking.status in ['pending', 'confirmed', 'completed']:
                messages.info(self.request, 'This booking has already been paid for.')
                return redirect('bookings:detail', pk=booking.id)
            else:
                messages.error(self.request, 'This booking is not available for payment.')
                return redirect('bookings:detail', pk=booking.id)
        
        context['booking'] = booking
        context['form'] = PaymentForm()
        
        # Use booking amount (40% of total) for payment
        payment_amount = booking.booking_amount
        context['payment_amount'] = payment_amount
        
        # Set Razorpay availability
        context['razorpay_available'] = razorpay_available
        context['razorpay_error'] = razorpay_error
        
        # Create Razorpay order if available
        if razorpay_available and razorpay_client:
            try:
                # Convert amount to paise (Razorpay expects amount in smallest currency unit)
                amount_in_paise = int(float(payment_amount) * 100)
                
                razorpay_order = razorpay_client.order.create({
                    'amount': amount_in_paise,
                    'currency': 'INR',
                    'receipt': f'booking_{booking.id}_{uuid.uuid4().hex[:8]}',
                    'payment_capture': 1
                })
                
                context['razorpay_order_id'] = razorpay_order['id']
                context['razorpay_key'] = settings.RAZORPAY_KEY_ID
                context['amount_in_paise'] = amount_in_paise
                
            except Exception as e:
                context['razorpay_order_id'] = None
                context['razorpay_available'] = False
                context['razorpay_error'] = f"Error creating Razorpay order: {str(e)}"
        else:
            context['razorpay_order_id'] = None
        
        return context
    
    def post(self, request, *args, **kwargs):
        booking_id = self.kwargs['booking_id']
        booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
        
        # Check if booking is still pending payment
        if booking.status != 'pending_payment':
            messages.error(request, 'This booking is not available for payment.')
            return redirect('bookings:detail', pk=booking.id)
        
        form = PaymentForm(request.POST)
        
        if form.is_valid():
            payment_method = form.cleaned_data['payment_method']
            
            if payment_method == 'credit_card':
                return self.process_credit_card_payment(request, booking, form)
            elif payment_method == 'razorpay':
                # Razorpay payment will be handled by JavaScript callback
                messages.info(request, 'Please complete the Razorpay payment.')
                return self.get(request, *args, **kwargs)
        
        context = self.get_context_data(**kwargs)
        context['form'] = form
        return self.render_to_response(context)
    
    def process_credit_card_payment(self, request, booking, form):
        """Process dummy credit card payment"""
        try:
            with transaction.atomic():
                # Create payment record with booking amount (40% of total)
                payment = Payment.objects.create(
                    booking=booking,
                    customer=request.user,
                    amount=booking.booking_amount,  # Pay only 40% of total
                    payment_method='credit_card',
                    card_last_four=form.cleaned_data['card_number'][-4:] if form.cleaned_data.get('card_number') else None,
                )
                
                # Simulate payment processing (90% success rate for demo)
                if random.choice([True] * 9 + [False]):
                    payment.status = 'completed'
                    # Only update booking status after successful payment
                    booking.status = 'pending'  # Changed from confirmed to pending for admin approval
                    booking.save()
                    
                    # Create invoice
                    Invoice.objects.create(payment=payment)
                    
                    messages.success(request, f'Advance payment of ₹{booking.booking_amount} processed successfully! Your booking is now confirmed. Remaining ₹{booking.remaining_amount} will be paid after service completion.')
                else:
                    payment.status = 'failed'
                    # Keep booking in pending_payment status
                    messages.error(request, 'Credit card payment failed. Please try again.')
                
                payment.save()
                return redirect('payments:success', payment_id=payment.id)
                
        except Exception as e:
            messages.error(request, f'Error processing payment: {str(e)}')
            return redirect('payments:process', booking_id=booking.id)

@csrf_exempt
@require_POST
def razorpay_callback(request):
    """Handle Razorpay payment callback"""
    try:
        # Parse JSON data
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            # Handle form data
            data = {
                'razorpay_payment_id': request.POST.get('razorpay_payment_id'),
                'razorpay_order_id': request.POST.get('razorpay_order_id'),
                'razorpay_signature': request.POST.get('razorpay_signature'),
                'booking_id': request.POST.get('booking_id'),
                'is_session_booking': request.POST.get('is_session_booking', 'false') == 'true'
            }
        
        razorpay_payment_id = data.get('razorpay_payment_id')
        razorpay_order_id = data.get('razorpay_order_id')
        razorpay_signature = data.get('razorpay_signature')
        booking_id = data.get('booking_id')
        is_session_booking = data.get('is_session_booking', False)
        
        # Handle session-based booking
        if is_session_booking:
            booking_data = request.session.get('pending_booking')
            if not booking_data:
                return JsonResponse({
                    'success': False,
                    'message': 'No pending booking found in session'
                })
        else:
            if not booking_id:
                return JsonResponse({
                    'success': False,
                    'message': 'Booking ID is required'
                })
            
            try:
                booking = Booking.objects.get(id=booking_id)
            except Booking.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'message': 'Booking not found'
                })
            
            # Only proceed if booking is still pending payment
            if booking.status != 'pending_payment':
                return JsonResponse({
                    'success': False,
                    'message': 'Booking is no longer available for payment!'
                })
        
        # Verify payment signature with Razorpay
        payment_verified = False
        payment_details = {}
        
        if razorpay_client and razorpay_available:
            try:
                # Create the signature verification payload
                params_dict = {
                    'razorpay_order_id': razorpay_order_id,
                    'razorpay_payment_id': razorpay_payment_id,
                    'razorpay_signature': razorpay_signature
                }
                
                # Verify signature
                razorpay_client.utility.verify_payment_signature(params_dict)
                payment_verified = True
                
                # Fetch payment details from Razorpay
                payment_details = razorpay_client.payment.fetch(razorpay_payment_id)
                
            except razorpay.errors.SignatureVerificationError:
                return JsonResponse({
                    'success': False,
                    'message': 'Payment signature verification failed!'
                })
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'message': f'Payment verification error: {str(e)}'
                })
        else:
            return JsonResponse({
                'success': False,
                'message': 'Razorpay service not available'
            })
        
        with transaction.atomic():
            # Handle session-based booking
            if is_session_booking:
                if payment_verified:
                    # Create booking from session data
                    booking = Booking.create_from_session(booking_data, request.user)
                    
                    # Create payment record
                    payment = Payment.objects.create(
                        booking=booking,
                        customer=request.user,
                        amount=booking.booking_amount,
                        payment_method='razorpay',
                        razorpay_payment_id=razorpay_payment_id,
                        status='completed',
                    )
                    
                    # Update booking status
                    booking.status = 'pending'
                    booking.save()
                    
                    # Create invoice
                    Invoice.objects.create(payment=payment)
                    
                    # Clear session data
                    if 'pending_booking' in request.session:
                        del request.session['pending_booking']
                    
                    return JsonResponse({
                        'success': True,
                        'message': f'Advance payment of ₹{booking.booking_amount} successful! Your booking is now confirmed. Remaining ₹{booking.remaining_amount} will be paid after service completion.',
                        'redirect_url': f'/payments/success/{payment.id}/',
                        'payment_details': {
                            'payment_id': razorpay_payment_id,
                            'order_id': razorpay_order_id,
                            'amount': payment_details.get('amount', 0) / 100,
                            'method': payment_details.get('method', 'unknown')
                        }
                    })
                else:
                    return JsonResponse({
                        'success': False,
                        'message': 'Payment verification failed!'
                    })
            else:
                # Handle existing booking payment
                payment = Payment.objects.create(
                    booking=booking,
                    customer=booking.customer,
                    amount=booking.booking_amount,
                    payment_method='razorpay',
                    razorpay_payment_id=razorpay_payment_id,
                    status='completed' if payment_verified else 'failed',
                )
                
                if payment_verified:
                    # Only update booking status after successful payment verification
                    booking.status = 'pending'
                    booking.save()
                    
                    # Create invoice
                    Invoice.objects.create(payment=payment)
                    
                    return JsonResponse({
                        'success': True,
                        'message': f'Advance payment of ₹{booking.booking_amount} successful! Your booking is now confirmed. Remaining ₹{booking.remaining_amount} will be paid after service completion.',
                        'redirect_url': f'/payments/success/{payment.id}/',
                        'payment_details': {
                            'payment_id': razorpay_payment_id,
                            'order_id': razorpay_order_id,
                            'amount': payment_details.get('amount', 0) / 100,
                            'method': payment_details.get('method', 'unknown')
                        }
                    })
                else:
                    return JsonResponse({
                        'success': False,
                        'message': 'Payment verification failed!'
                    })
            
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid JSON data'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error processing payment: {str(e)}'
        })

class PaymentSuccessView(LoginRequiredMixin, TemplateView):
    template_name = 'payments/success.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment_id = self.kwargs['payment_id']
        context['payment'] = get_object_or_404(Payment, id=payment_id, customer=self.request.user)
        return context

class InvoiceView(LoginRequiredMixin, TemplateView):
    template_name = 'payments/invoice.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment_id = self.kwargs['payment_id']
        payment = get_object_or_404(Payment, id=payment_id)
        
        # Allow admin users to view any invoice, customers can only view their own
        if self.request.user.user_type != 'admin' and payment.customer != self.request.user:
            messages.error(self.request, 'You do not have permission to view this invoice.')
            return redirect('accounts:dashboard')
        
        context['payment'] = payment
        try:
            context['invoice'] = payment.invoice
        except:
            # Create invoice if it doesn't exist
            context['invoice'] = Invoice.objects.create(payment=payment)
        
        return context

class PaymentHistoryView(LoginRequiredMixin, ListView):
    model = Payment
    context_object_name = 'payments'
    paginate_by = 10
    
    def get_template_names(self):
        # Use worker-specific template for workers
        if self.request.user.user_type == 'worker':
            return ['payments/worker_history.html']
        else:
            return ['payments/history.html']
    
    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'customer':
            return Payment.objects.filter(customer=user).select_related('booking', 'booking__service').order_by('-payment_date')
        elif user.user_type == 'worker':
            # Workers can see only balance (60%) payments for their assigned bookings
            return Payment.objects.filter(
                booking__worker=user,
                amount=models.F('booking__remaining_amount')
            ).select_related('customer', 'booking', 'booking__service').order_by('-payment_date')
        elif user.user_type == 'admin':
            return Payment.objects.all().select_related('customer', 'booking', 'booking__service').order_by('-payment_date')
        else:
            return Payment.objects.none()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        if user.user_type == 'customer':
            # Calculate payment statistics for customer
            payments = self.get_queryset()
            context['total_paid'] = sum(p.amount for p in payments if p.status == 'completed')
            context['total_transactions'] = payments.filter(status='completed').count()
            context['pending_payments'] = payments.filter(status='pending').count()
            context['failed_payments'] = payments.filter(status='failed').count()
        elif user.user_type == 'worker':
            # Only sum balance (60%) payments
            payments = self.get_queryset()
            context['total_earnings'] = sum(p.amount for p in payments if p.status == 'completed')
            context['completed_jobs'] = payments.filter(status='completed').count()
            context['pending_payments'] = payments.filter(status='pending').count()
        
        return context