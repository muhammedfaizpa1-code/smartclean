from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, DetailView, UpdateView
from django.urls import reverse_lazy
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import timezone
from decimal import Decimal
from .models import Booking, Service, AdditionalService
from .forms import BookingForm, BookingUpdateForm, BookingRescheduleForm, BookingCancelForm
from apps.payments.models import Payment

class BookingListView(LoginRequiredMixin, ListView):
    model = Booking
    context_object_name = 'bookings'
    paginate_by = 12
    
    def get_template_names(self):
        # Use worker-specific template for workers
        if self.request.user.user_type == 'worker':
            return ['bookings/worker_list.html']
        else:
            return ['bookings/list.html']
    
    def get_queryset(self):
        user = self.request.user
        queryset = Booking.objects.select_related('customer', 'worker', 'service', 'service_address')
        
        if user.user_type == 'customer':
            # Show only bookings that have been saved to database (after payment)
            queryset = queryset.filter(customer=user).exclude(status='pending_creation')
        elif user.user_type == 'worker':
            queryset = queryset.filter(worker=user)
        elif user.user_type == 'admin':
            queryset = queryset.all()
        else:
            queryset = queryset.none()
        
        # Filter by status if provided
        status = self.request.GET.get('status')
        if status and status in dict(Booking.STATUS_CHOICES):
            queryset = queryset.filter(status=status)
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            from django.db import models
            queryset = queryset.filter(
                models.Q(id__icontains=search) |
                models.Q(customer__username__icontains=search) |
                models.Q(customer__first_name__icontains=search) |
                models.Q(customer__last_name__icontains=search) |
                models.Q(service__name__icontains=search)
            )
        
        return queryset.order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['status_choices'] = Booking.STATUS_CHOICES
        context['current_status'] = self.request.GET.get('status', '')
        context['search_query'] = self.request.GET.get('search', '')
        
        # Add worker-specific context
        if self.request.user.user_type == 'worker':
            context['active_jobs_count'] = self.get_queryset().filter(
                status__in=['confirmed', 'in_progress']
            ).count()
            context['completed_jobs_count'] = self.get_queryset().filter(
                status='completed'
            ).count()
            context['pending_jobs_count'] = self.get_queryset().filter(
                status='pending'
            ).count()
        
        return context

class BookingCreateView(LoginRequiredMixin, CreateView):
    model = Booking
    form_class = BookingForm
    template_name = 'bookings/create.html'
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        # Ensure only customers can create bookings
        if self.request.user.user_type != 'customer':
            messages.error(self.request, 'Only customers can create bookings.')
            return redirect('accounts:dashboard')
        
        try:
            # Instead of saving to database, store in session
            booking_data = {
                'service_id': form.cleaned_data['service'].id,
                # 'cleaning_type': form.cleaned_data['cleaning_type'],
                'house_area': str(form.cleaned_data['house_area']),
                'number_of_rooms': form.cleaned_data['number_of_rooms'],
                'service_address_id': form.cleaned_data['service_address'].id,
                'scheduled_date': form.cleaned_data['scheduled_date'].isoformat(),
                'special_instructions': form.cleaned_data['special_instructions'],
                'additional_services': self.request.POST.getlist('additional_services'),
            }
            
            # Store booking data in session
            self.request.session['pending_booking'] = booking_data
            
            messages.success(
                self.request, 
                'Booking details saved! Please complete payment to confirm your booking.'
            )
            
            # Redirect to session-based payment page
            return redirect('payments:process_session')
                
        except Exception as e:
            messages.error(self.request, f'Error processing booking: {str(e)}')
            return self.form_invalid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['services'] = Service.objects.filter(is_active=True)
        context['additional_services'] = AdditionalService.objects.filter(is_active=True)
        return context

class BookingDetailView(LoginRequiredMixin, DetailView):
    model = Booking
    context_object_name = 'booking'
    
    def get_template_names(self):
        # Use worker-specific template for workers
        if self.request.user.user_type == 'worker':
            return ['bookings/worker_detail.html']
        else:
            return ['bookings/detail.html']
    
    def get_queryset(self):
        user = self.request.user
        queryset = Booking.objects.select_related('customer', 'worker', 'service', 'service_address')
        
        if user.user_type == 'customer':
            return queryset.filter(customer=user)
        elif user.user_type == 'worker':
            return queryset.filter(worker=user)
        elif user.user_type == 'admin':
            return queryset.all()
        
        return queryset.none()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        booking = self.object
        
        # Forms
        context['update_form'] = BookingUpdateForm(user=self.request.user, instance=booking)
        context['reschedule_form'] = BookingRescheduleForm(instance=booking)
        context['cancel_form'] = BookingCancelForm()
        
        # Check permissions
        context['can_update'] = (
            self.request.user.user_type in ['worker', 'admin'] or
            (self.request.user.user_type == 'customer' and booking.can_be_cancelled)
        )
        context['can_reschedule'] = (
            self.request.user == booking.customer and booking.can_be_rescheduled
        )
        context['can_cancel'] = (
            self.request.user == booking.customer and booking.can_be_cancelled
        )
        
        # Add payment context for workers
        if self.request.user.user_type == 'worker':
            remaining_payment = None
            if booking.status == 'completed':
                # Find the remaining payment record
                remaining_payment = Payment.objects.filter(
                    booking=booking,
                    amount=booking.remaining_amount
                ).first()
            
            context['remaining_payment'] = remaining_payment
        
        return context

class BookingUpdateView(LoginRequiredMixin, UpdateView):
    model = Booking
    form_class = BookingUpdateForm
    template_name = 'bookings/update.html'
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'worker':
            return Booking.objects.filter(worker=user)
        elif user.user_type == 'admin':
            return Booking.objects.all()
        return Booking.objects.none()
    
    def form_valid(self, form):
        old_status = self.object.status
        old_worker = self.object.worker
        
        response = super().form_valid(form)
        
        # Record worker assignment change
        if old_worker != self.object.worker:
            if self.object.worker:
                messages.success(
                    self.request,
                    f'Booking assigned to {self.object.worker.get_full_name()}'
                )
            else:
                messages.success(self.request, 'Worker assignment removed')
        
        messages.success(self.request, 'Booking updated successfully!')
        return response
    
    def get_success_url(self):
        return reverse_lazy('bookings:detail', kwargs={'pk': self.object.pk})

@login_required
def reschedule_booking(request, pk):
    """Reschedule a booking"""
    booking = get_object_or_404(Booking, pk=pk, customer=request.user)
    
    if not booking.can_be_rescheduled:
        messages.error(request, 'This booking cannot be rescheduled.')
        return redirect('bookings:detail', pk=pk)
    
    if request.method == 'POST':
        form = BookingRescheduleForm(request.POST, instance=booking)
        if form.is_valid():
            old_date = booking.scheduled_date
            reason = form.cleaned_data['reason']
            
            # Update booking
            form.save()
            
            messages.success(request, 'Booking rescheduled successfully!')
            return redirect('bookings:detail', pk=pk)
    else:
        form = BookingRescheduleForm(instance=booking)
    
    return render(request, 'bookings/reschedule.html', {
        'booking': booking,
        'form': form
    })

@login_required
def cancel_booking(request, pk):
    """Cancel a booking"""
    booking = get_object_or_404(Booking, pk=pk, customer=request.user)

    # Prevent cancellation if a worker is assigned
    if booking.worker is not None:
        messages.error(request, 'This booking cannot be cancelled because a worker has already been assigned.')
        return redirect('bookings:detail', pk=pk)

    if not booking.can_be_cancelled:
        messages.error(request, 'This booking cannot be cancelled.')
        return redirect('bookings:detail', pk=pk)

    # Find the latest completed payment for this booking
    from apps.payments.models import Payment
    latest_payment = (
        Payment.objects.filter(booking=booking, status='completed')
        .order_by('-payment_date').first()
    )
    paid_amount = latest_payment.amount if latest_payment else Decimal('0.00')
    refund_amount = paid_amount * Decimal('0.5') if paid_amount else Decimal('0.00')

    if request.method == 'POST':
        form = BookingCancelForm(request.POST)
        if form.is_valid():
            reason = form.cleaned_data['reason']

            # Update booking
            booking.status = 'cancelled'
            booking.save()

            # Record refund in payment history if there was a payment
            if refund_amount > 0:
                Payment.objects.create(
                    booking=booking,
                    customer=booking.customer,
                    amount=refund_amount,
                    payment_method=latest_payment.payment_method if latest_payment else 'cash',
                    status='refunded',
                )

            messages.success(request, 'Booking cancelled successfully!')
            return redirect('bookings:detail', pk=pk)
    else:
        form = BookingCancelForm()

    return render(request, 'bookings/cancel.html', {
        'booking': booking,
        'form': form,
        'refund_amount': refund_amount,
    })

@login_required
@require_POST
def calculate_price(request):
    """AJAX endpoint to calculate booking price"""
    try:
        # Get form data
        service_id = request.POST.get('service')
        # cleaning_type = request.POST.get('cleaning_type', 'standard')
        rooms = request.POST.get('rooms', 0)
        area = request.POST.get('area', 0)
        additional_services = request.POST.getlist('additional_services')
        
        # Validate inputs
        if not service_id:
            return JsonResponse({'error': 'Please select a service'})
        
        try:
            rooms = int(rooms)
            area = float(area)
        except (ValueError, TypeError):
            return JsonResponse({'error': 'Please enter valid numbers for rooms and area'})
        
        if rooms <= 0 or area <= 0:
            return JsonResponse({'error': 'Please enter valid values for rooms and area'})
        
        # Get service
        try:
            service = Service.objects.get(id=service_id, is_active=True)
        except Service.DoesNotExist:
            return JsonResponse({'error': 'Invalid service selected'})
        
        # Calculate base price using Decimal for precision
        base_price = (
            service.price_per_room * Decimal(str(rooms)) +
            service.price_per_sqft * Decimal(str(area))
        )
        
        # Remove cleaning type multiplier logic
        # if cleaning_type == 'deep':
        #     base_price *= Decimal('1.8')
        # elif cleaning_type == 'move_in_out':
        #     base_price *= Decimal('2.0')
        
        # Calculate additional services price
        additional_price = Decimal('0.00')
        if additional_services:
            additional_services_qs = AdditionalService.objects.filter(id__in=additional_services, is_active=True)
            additional_price = sum(service.price for service in additional_services_qs)
        
        total_price = base_price + additional_price
        
        return JsonResponse({'total_price': float(total_price)})
    except Exception as e:
        return JsonResponse({'error': str(e)})

@login_required
@require_POST
def worker_update_status(request, pk):
    """Worker updates job status and handles remaining payment collection"""
    booking = get_object_or_404(Booking, pk=pk, worker=request.user)
    
    if request.user.user_type != 'worker':
        messages.error(request, 'Only workers can update job status.')
        return redirect('bookings:detail', pk=pk)
    
    new_status = request.POST.get('status')
    if not new_status or new_status not in dict(Booking.STATUS_CHOICES):
        messages.error(request, 'Invalid status provided.')
        return redirect('bookings:detail', pk=pk)
    
    old_status = booking.status
    
    # Validate status transitions
    valid_transitions = {
        'pending': ['confirmed'],
        'confirmed': ['in_progress'],
        'in_progress': ['completed'],
        'completed': []  # No further transitions from completed
    }
    
    if old_status not in valid_transitions or new_status not in valid_transitions.get(old_status, []):
        messages.error(request, f'Cannot change status from {booking.get_status_display()} to {dict(Booking.STATUS_CHOICES)[new_status]}.')
        return redirect('bookings:detail', pk=pk)
    
    try:
        with transaction.atomic():
            booking.status = new_status
            booking.save()
            
            # If job is completed, check if remaining payment is needed
            if new_status == 'completed':
                # Check if there's already a payment for the remaining amount
                existing_remaining_payment = Payment.objects.filter(
                    booking=booking,
                    amount=booking.remaining_amount
                ).first()
                
                if not existing_remaining_payment:
                    # Create a pending payment for the remaining amount
                    Payment.objects.create(
                        booking=booking,
                        customer=booking.customer,
                        amount=booking.remaining_amount,
                        payment_method='cash',  # Default to cash for remaining payment
                        status='pending'
                    )
                    
                    messages.success(
                        request, 
                        f'Job marked as completed! Remaining amount of ₹{booking.remaining_amount} needs to be collected from the customer.'
                    )
                elif existing_remaining_payment.status == 'pending':
                    messages.success(
                        request, 
                        f'Job marked as completed! Remaining amount of ₹{booking.remaining_amount} needs to be collected from the customer.'
                    )
                else:
                    messages.success(request, 'Job marked as completed! All payments have been received.')
            else:
                messages.success(request, f'Job status updated to {booking.get_status_display()}.')
            
            # Create notification for customer
            from apps.notifications.models import Notification
            Notification.create_notification(
                recipient=booking.customer,
                title=f"Job Status Updated",
                message=f"Your {booking.service.name} job has been updated to {booking.get_status_display()}.",
                notification_type='status_update',
                priority='medium',
                booking=booking
            )
            
    except Exception as e:
        messages.error(request, f'Error updating job status: {str(e)}')
    
    return redirect('bookings:detail', pk=pk)

@login_required
@require_POST
def collect_remaining_payment(request, pk):
    """Worker collects remaining payment from customer"""
    booking = get_object_or_404(Booking, pk=pk, worker=request.user)
    
    if request.user.user_type != 'worker':
        messages.error(request, 'Only workers can collect payments.')
        return redirect('bookings:detail', pk=pk)
    
    if booking.status != 'completed':
        messages.error(request, 'Can only collect remaining payment for completed jobs.')
        return redirect('bookings:detail', pk=pk)
    
    payment_method = request.POST.get('payment_method', 'cash')
    if payment_method not in dict(Payment.PAYMENT_METHODS):
        payment_method = 'cash'
    
    try:
        with transaction.atomic():
            # Find the pending payment for remaining amount
            remaining_payment = Payment.objects.filter(
                booking=booking,
                amount=booking.remaining_amount,
                status='pending'
            ).first()
            
            if not remaining_payment:
                messages.error(request, 'No pending remaining payment found.')
                return redirect('bookings:detail', pk=pk)
            
            # Update payment status to completed
            remaining_payment.payment_method = payment_method
            remaining_payment.status = 'completed'
            remaining_payment.save()
            
            # Create invoice for the remaining payment
            from apps.payments.models import Invoice
            Invoice.objects.create(payment=remaining_payment)
            
            messages.success(
                request, 
                f'Remaining payment of ₹{booking.remaining_amount} collected successfully via {remaining_payment.get_payment_method_display()}.'
            )
            
            # Create notification for customer
            from apps.notifications.models import Notification
            Notification.create_notification(
                recipient=booking.customer,
                title="Payment Completed",
                message=f"Remaining payment of ₹{booking.remaining_amount} has been collected for your {booking.service.name} service.",
                notification_type='payment_completed',
                priority='medium',
                booking=booking
            )
            
    except Exception as e:
        messages.error(request, f'Error collecting payment: {str(e)}')
    
    return redirect('bookings:detail', pk=pk)