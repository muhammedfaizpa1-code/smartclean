from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView, TemplateView, UpdateView, ListView, DeleteView
from django.urls import reverse_lazy
from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Avg, Q
from django.utils import timezone
from datetime import datetime, timedelta
from .forms import CustomerSignUpForm, WorkerSignUpForm, UserProfileForm, AddressForm, CustomPasswordChangeForm
from .models import User, Address
from apps.bookings.models import Booking
from apps.reviews.models import Review

class ChooseRegisterTypeView(TemplateView):
    template_name = 'registration/choose_register_type.html'

class CustomerSignUpView(CreateView):
    form_class = CustomerSignUpForm
    template_name = 'registration/customer_signup.html'
    success_url = reverse_lazy('accounts:dashboard')
    
    def form_valid(self, form):
        try:
            with transaction.atomic():
                response = super().form_valid(form)
                login(self.request, self.object)
                messages.success(self.request, 'Welcome to SmartClean! Your customer account has been created successfully.')
                return response
        except Exception as e:
            messages.error(self.request, f'Error creating account: {str(e)}')
            return self.form_invalid(form)

class WorkerSignUpView(CreateView):
    form_class = WorkerSignUpForm
    template_name = 'registration/worker_signup.html'
    success_url = reverse_lazy('accounts:dashboard')
    
    def form_valid(self, form):
        try:
            with transaction.atomic():
                response = super().form_valid(form)
                login(self.request, self.object)
                messages.success(self.request, 'Welcome to SmartClean! Your worker account has been created successfully.')
                return response
        except Exception as e:
            messages.error(self.request, f'Error creating account: {str(e)}')
            return self.form_invalid(form)

class DashboardView(LoginRequiredMixin, TemplateView):
    def get_template_names(self):
        user_type = self.request.user.user_type
        # Use worker base template for workers
        if user_type == 'worker':
            return ['dashboard/worker.html']
        else:
            return [f'dashboard/{user_type}.html']
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        if user.user_type == 'customer':
            # Show only confirmed bookings (exclude session-based pending ones)
            context['recent_bookings'] = Booking.objects.filter(
                customer=user
            ).exclude(status='pending_creation').order_by('-created_at')[:5]
        elif user.user_type == 'worker':
            context['assigned_bookings'] = Booking.objects.filter(worker=user).order_by('scheduled_date')[:5]
            # Add count for sidebar notification
            context['assigned_jobs_count'] = Booking.objects.filter(
                worker=user, 
                status__in=['confirmed', 'in_progress']
            ).count()
        elif user.user_type == 'admin':
            context['total_bookings'] = Booking.objects.exclude(status='pending_creation').count()
            context['pending_bookings'] = Booking.objects.filter(status='pending').count()
            context['total_customers'] = User.objects.filter(role__name='customer').count()
            context['total_workers'] = User.objects.filter(role__name='worker').count()
        
        return context

class ProfileView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserProfileForm
    success_url = reverse_lazy('accounts:profile')
    
    def get_template_names(self):
        # Use worker base template for workers
        if self.request.user.user_type == 'worker':
            return ['accounts/profile_worker.html']
        else:
            return ['accounts/profile.html']
    
    def get_object(self):
        return self.request.user
    
    def form_valid(self, form):
        messages.success(self.request, 'Profile updated successfully!')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['addresses'] = self.request.user.addresses.all()
        
        # Add worker performance data if user is a worker
        if self.request.user.user_type == 'worker':
            worker = self.request.user
            
            # Get current month and year
            now = timezone.now()
            current_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            
            # Get all bookings for this worker
            all_bookings = Booking.objects.filter(worker=worker)
            completed_bookings = all_bookings.filter(status='completed')
            
            # This month's bookings
            this_month_bookings = completed_bookings.filter(
                created_at__gte=current_month_start
            )
            
            # Calculate total jobs completed
            total_jobs_completed = completed_bookings.count()
            
            # Calculate this month's earnings
            this_month_earnings = sum(
                booking.total_price for booking in this_month_bookings
            )
            
            # Calculate average rating
            reviews = Review.objects.filter(worker=worker)
            if reviews.exists():
                avg_rating = reviews.aggregate(avg_rating=Avg('rating'))['avg_rating']
                avg_rating = round(avg_rating, 1) if avg_rating else 0
            else:
                avg_rating = 0
            
            # Calculate on-time rate (assuming completed jobs are on-time for demo)
            # In a real system, you'd track actual completion times vs scheduled times
            total_assigned = all_bookings.filter(
                status__in=['completed', 'in_progress', 'confirmed']
            ).count()
            
            if total_assigned > 0:
                # For demo purposes, calculate based on completed vs total assigned
                on_time_rate = round((completed_bookings.count() / total_assigned) * 100)
            else:
                on_time_rate = 0
            
            # Add performance data to context
            context.update({
                'total_jobs_completed': total_jobs_completed,
                'this_month_earnings': this_month_earnings,
                'average_rating': avg_rating,
                'on_time_rate': on_time_rate,
                'total_reviews': reviews.count(),
            })
        
        return context

class ChangePasswordView(LoginRequiredMixin, TemplateView):
    template_name = 'accounts/change_password.html'
    
    def get_template_names(self):
        # Use worker base template for workers
        if self.request.user.user_type == 'worker':
            return ['accounts/change_password_worker.html']
        else:
            return ['accounts/change_password.html']
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = CustomPasswordChangeForm(user=self.request.user)
        return context
    
    def post(self, request, *args, **kwargs):
        form = CustomPasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # Important to keep user logged in
            messages.success(request, 'Your password has been changed successfully!')
            return redirect('accounts:profile')
        else:
            context = self.get_context_data(**kwargs)
            context['form'] = form
            return self.render_to_response(context)

class AddressListView(LoginRequiredMixin, ListView):
    model = Address
    template_name = 'accounts/address_list.html'
    context_object_name = 'addresses'
    
    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

class AddressCreateView(LoginRequiredMixin, CreateView):
    model = Address
    form_class = AddressForm
    template_name = 'accounts/address_form.html'
    success_url = reverse_lazy('accounts:address_list')
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, 'Address added successfully!')
        return super().form_valid(form)

class AddressUpdateView(LoginRequiredMixin, UpdateView):
    model = Address
    form_class = AddressForm
    template_name = 'accounts/address_form.html'
    success_url = reverse_lazy('accounts:address_list')
    
    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        messages.success(self.request, 'Address updated successfully!')
        return super().form_valid(form)

class AddressDeleteView(LoginRequiredMixin, DeleteView):
    model = Address
    template_name = 'accounts/address_confirm_delete.html'
    success_url = reverse_lazy('accounts:address_list')
    
    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)
    
    def delete(self, request, *args, **kwargs):
        address = self.get_object()
        
        # Prevent deletion of the only address
        if self.request.user.addresses.count() == 1:
            messages.error(request, 'You cannot delete your only address.')
            return redirect('accounts:address_list')
        
        # If deleting default address, make another one default
        if address.is_default:
            other_address = self.request.user.addresses.exclude(pk=address.pk).first()
            if other_address:
                other_address.is_default = True
                other_address.save()
        
        messages.success(request, 'Address deleted successfully!')
        return super().delete(request, *args, **kwargs)