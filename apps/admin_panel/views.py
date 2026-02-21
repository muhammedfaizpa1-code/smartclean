from django.shortcuts import render, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView, DetailView, UpdateView
from django.contrib import messages
from django.shortcuts import redirect
from django.db.models import Count, Avg, Sum, Q
from django.utils import timezone
from django.urls import reverse_lazy
from datetime import datetime, timedelta
from apps.accounts.models import User, Role
from apps.bookings.models import Booking, Service
from apps.bookings.forms import BookingUpdateForm
from apps.payments.models import Payment
from apps.reviews.models import Review
from apps.notifications.models import Notification
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.utils.decorators import method_decorator
from django.db.models import Avg
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import json
from django.core.exceptions import PermissionDenied
from apps.bookings.forms import AdditionalServiceForm
from apps.bookings.models import AdditionalService
from django import forms

class AdminRequiredMixin(LoginRequiredMixin):
    """Mixin to ensure only admin users can access admin views"""
    
    def dispatch(self, request, *args, **kwargs):
        if not (request.user.is_authenticated and request.user.user_type == 'admin'):
            messages.error(request, 'Access denied. Administrator privileges required.')
            return redirect('accounts:dashboard')
        return super().dispatch(request, *args, **kwargs)

class AdminDashboardView(AdminRequiredMixin, TemplateView):
    template_name = 'dashboard/admin.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get current date and time ranges
        now = timezone.now()
        today = now.date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)
        
        # Basic stats
        context['total_bookings'] = Booking.objects.exclude(status='pending_creation').count()
        context['pending_bookings'] = Booking.objects.filter(status='pending').count()
        context['total_customers'] = User.objects.filter(role__name='customer').count()
        context['total_workers'] = User.objects.filter(role__name='worker').count()
        
        # Recent bookings for the table
        context['recent_bookings'] = Booking.objects.exclude(
            status='pending_creation'
        ).select_related(
            'customer', 'worker', 'service', 'service_address'
        ).order_by('-created_at')[:10]
        
        # Additional stats for dashboard
        context['today_bookings'] = Booking.objects.filter(
            created_at__date=today
        ).exclude(status='pending_creation').count()
        
        context['week_completed'] = Booking.objects.filter(
            status='completed',
            created_at__date__gte=week_ago
        ).count()
        
        # Calculate average rating
        avg_rating = Review.objects.aggregate(avg_rating=Avg('rating'))['avg_rating']
        context['avg_rating'] = round(avg_rating, 1) if avg_rating else 'N/A'
        
        # Calculate monthly revenue
        monthly_payments = Payment.objects.filter(
            status='completed',
            payment_date__date__gte=month_ago
        ).aggregate(total=Sum('amount'))['total']
        context['monthly_revenue'] = monthly_payments or 0
        
        return context

class AdminBookingListView(AdminRequiredMixin, TemplateView):
    template_name = 'admin/bookings/list.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get all bookings excluding session-based ones
        bookings = Booking.objects.exclude(
            status='pending_creation'
        ).select_related(
            'customer', 'worker', 'service', 'service_address'
        ).order_by('-created_at')
        
        # Apply filters
        status_filter = self.request.GET.get('status')
        if status_filter:
            bookings = bookings.filter(status=status_filter)
        
        search_query = self.request.GET.get('search')
        if search_query:
            bookings = bookings.filter(
                Q(id__icontains=search_query) |
                Q(customer__first_name__icontains=search_query) |
                Q(customer__last_name__icontains=search_query) |
                Q(customer__email__icontains=search_query) |
                Q(service__name__icontains=search_query)
            )
        
        context['bookings'] = bookings[:50]  # Limit for performance
        context['status_choices'] = Booking.STATUS_CHOICES
        context['current_status'] = status_filter or ''
        context['search_query'] = search_query or ''
        
        return context

class AdminBookingDetailView(AdminRequiredMixin, DetailView):
    model = Booking
    template_name = 'admin/bookings/detail.html'
    context_object_name = 'booking'
    
    def get_queryset(self):
        return Booking.objects.select_related(
            'customer', 'worker', 'service', 'service_address'
        ).prefetch_related('additional_services', 'payments')

class AdminBookingUpdateView(AdminRequiredMixin, UpdateView):
    model = Booking
    form_class = BookingUpdateForm
    template_name = 'bookings/update.html'
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        messages.success(self.request, 'Booking updated successfully!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('admin_panel:booking_detail', kwargs={'pk': self.object.pk})

class AdminUserListView(AdminRequiredMixin, TemplateView):
    template_name = 'admin/users/list.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # User statistics
        context['total_users'] = User.objects.count()
        context['total_customers'] = User.objects.filter(role__name='customer').count()
        context['total_workers'] = User.objects.filter(role__name='worker').count()
        context['total_admins'] = User.objects.filter(role__name='admin').count()
        
        # Get users with filters
        users = User.objects.select_related('role').order_by('-date_joined')
        
        user_type_filter = self.request.GET.get('user_type')
        if user_type_filter:
            users = users.filter(role__name=user_type_filter)
        
        status_filter = self.request.GET.get('status')
        if status_filter == 'active':
            users = users.filter(is_active=True)
        elif status_filter == 'inactive':
            users = users.filter(is_active=False)
        
        search_query = self.request.GET.get('search')
        if search_query:
            users = users.filter(
                Q(username__icontains=search_query) |
                Q(first_name__icontains=search_query) |
                Q(last_name__icontains=search_query) |
                Q(email__icontains=search_query)
            )
        
        context['users'] = users[:50]  # Limit for performance
        context['current_user_type'] = user_type_filter or ''
        context['current_status'] = status_filter or ''
        context['search_query'] = search_query or ''
        
        return context

class AdminServicesView(AdminRequiredMixin, TemplateView):
    template_name = 'admin/services/list.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get services with booking counts
        services = Service.objects.annotate(
            booking_count=Count('booking'),
            avg_rating=Avg('booking__review__rating')
        ).order_by('-booking_count')
        
        context['services'] = services
        context['total_services'] = services.count()
        context['active_services'] = services.filter(is_active=True).count()
        
        return context

class AdminPaymentsView(AdminRequiredMixin, TemplateView):
    template_name = 'admin/payments/list.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get payments with related data
        payments = Payment.objects.select_related(
            'customer', 'booking', 'booking__service'
        ).order_by('-payment_date')
        
        # Apply filters
        status_filter = self.request.GET.get('status')
        if status_filter:
            payments = payments.filter(status=status_filter)
        
        method_filter = self.request.GET.get('method')
        if method_filter:
            payments = payments.filter(payment_method=method_filter)
        
        search_query = self.request.GET.get('search')
        if search_query:
            payments = payments.filter(
                Q(transaction_id__icontains=search_query) |
                Q(customer__first_name__icontains=search_query) |
                Q(customer__last_name__icontains=search_query) |
                Q(customer__email__icontains=search_query)
            )
        
        context['payments'] = payments[:50]
        context['status_choices'] = Payment.STATUS_CHOICES
        context['method_choices'] = Payment.PAYMENT_METHODS
        context['current_status'] = status_filter or ''
        context['current_method'] = method_filter or ''
        context['search_query'] = search_query or ''
        
        # Payment statistics
        context['total_payments'] = Payment.objects.count()
        context['completed_payments'] = Payment.objects.filter(status='completed').count()
        context['total_revenue'] = Payment.objects.filter(
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or 0
        context['pending_payments'] = Payment.objects.filter(status='pending').count()
        
        return context

class AdminReviewsView(AdminRequiredMixin, TemplateView):
    template_name = 'admin/reviews/list.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get reviews with related data
        reviews = Review.objects.select_related(
            'customer', 'worker', 'booking', 'booking__service'
        ).order_by('-created_at')
        
        # Apply filters
        rating_filter = self.request.GET.get('rating')
        if rating_filter:
            reviews = reviews.filter(rating=rating_filter)
        
        search_query = self.request.GET.get('search')
        if search_query:
            reviews = reviews.filter(
                Q(customer__first_name__icontains=search_query) |
                Q(customer__last_name__icontains=search_query) |
                Q(worker__first_name__icontains=search_query) |
                Q(worker__last_name__icontains=search_query) |
                Q(comment__icontains=search_query)
            )
        
        context['reviews'] = reviews[:50]
        context['rating_choices'] = Review.RATING_CHOICES
        context['current_rating'] = rating_filter or ''
        context['search_query'] = search_query or ''
        
        # Review statistics
        context['total_reviews'] = Review.objects.count()
        context['avg_rating'] = Review.objects.aggregate(
            avg=Avg('rating')
        )['avg'] or 0
        context['five_star_reviews'] = Review.objects.filter(rating=5).count()
        context['low_rating_reviews'] = Review.objects.filter(rating__lte=2).count()
        
        return context



class AdminReportsView(AdminRequiredMixin, TemplateView):
    template_name = 'admin/reports/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Generate various reports
        now = timezone.now()
        today = now.date()
        month_ago = today - timedelta(days=30)
        
        # Booking reports
        context['daily_bookings'] = self.get_daily_bookings_report()
        context['service_popularity'] = self.get_service_popularity_report()
        context['service_performance'] = self.get_service_performance_report()
        context['worker_performance'] = self.get_worker_performance_report()
        context['top_customers'] = self.get_top_customers_report()
        context['customer_satisfaction'] = self.get_customer_satisfaction_report()
        context['revenue_breakdown'] = self.get_revenue_breakdown_report()
        
        # Growth metrics
        context['new_customers_this_month'] = User.objects.filter(
            role__name='customer',
            date_joined__date__gte=month_ago
        ).count()
        
        context['bookings_this_month'] = Booking.objects.filter(
            created_at__date__gte=month_ago
        ).exclude(status='pending_creation').count()
        
        context['revenue_this_month'] = Payment.objects.filter(
            status='completed',
            payment_date__date__gte=month_ago
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        return context
    
    def get_daily_bookings_report(self):
        """Get daily bookings for the last 30 days"""
        data = []
        for i in range(30):
            date = timezone.now().date() - timedelta(days=i)
            count = Booking.objects.filter(
                created_at__date=date
            ).exclude(status='pending_creation').count()
            data.append({
                'date': date.strftime('%Y-%m-%d'),
                'bookings': count
            })
        return list(reversed(data))
    
    def get_service_popularity_report(self):
        """Get service popularity based on bookings"""
        return Service.objects.annotate(
            booking_count=Count('booking')
        ).filter(booking_count__gt=0).order_by('-booking_count')[:5]
    
    def get_service_performance_report(self):
        """Get service performance with revenue and ratings"""
        return Service.objects.annotate(
            booking_count=Count('booking'),
            total_revenue=Sum('booking__payments__amount'),
            avg_rating=Avg('booking__review__rating')
        ).filter(booking_count__gt=0).order_by('-total_revenue')
    
    def get_worker_performance_report(self):
        """Get worker performance metrics"""
        return User.objects.filter(
            role__name='worker'
        ).annotate(
            completed_jobs=Count('assigned_bookings', filter=Q(assigned_bookings__status='completed')),
            total_earnings=Sum('assigned_bookings__payments__amount'),
            avg_rating=Avg('reviews_received__rating')
        ).filter(completed_jobs__gt=0).order_by('-completed_jobs')[:10]
    
    def get_top_customers_report(self):
        """Get top customers by spending"""
        return User.objects.filter(
            role__name='customer'
        ).annotate(
            booking_count=Count('bookings'),
            total_spent=Sum('bookings__payments__amount')
        ).filter(booking_count__gt=0).order_by('-total_spent')[:10]
    
    def get_customer_satisfaction_report(self):
        """Get customer satisfaction metrics"""
        return {
            'total_reviews': Review.objects.count(),
            'avg_rating': Review.objects.aggregate(avg=Avg('rating'))['avg'] or 0,
            'rating_distribution': {
                5: Review.objects.filter(rating=5).count(),
                4: Review.objects.filter(rating=4).count(),
                3: Review.objects.filter(rating=3).count(),
                2: Review.objects.filter(rating=2).count(),
                1: Review.objects.filter(rating=1).count(),
            }
        }
    
    def get_revenue_breakdown_report(self):
        """Get revenue breakdown by service and payment method"""
        # Get payment method breakdown
        payment_methods = Payment.objects.filter(
            status='completed'
        ).values('payment_method').annotate(
            total=Sum('amount'),
            count=Count('id')
        ).order_by('-total')
        
        # Calculate total revenue for percentage
        total_revenue = sum(method['total'] for method in payment_methods)
        
        # Add percentage to each method
        for method in payment_methods:
            method['percentage'] = round((method['total'] / total_revenue * 100) if total_revenue > 0 else 0, 1)
        
        return {
            'by_service': Service.objects.annotate(
                revenue=Sum('booking__payments__amount')
            ).filter(revenue__gt=0).order_by('-revenue'),
            'by_payment_method': payment_methods
        }



class AdminNotificationView(AdminRequiredMixin, TemplateView):
    template_name = 'admin/notifications/list.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get all notifications for admin view
        notifications = Notification.objects.select_related(
            'recipient', 'booking', 'payment'
        ).order_by('-created_at')
        
        # Apply filters
        notification_type = self.request.GET.get('type')
        if notification_type:
            notifications = notifications.filter(notification_type=notification_type)
        
        read_status = self.request.GET.get('read')
        if read_status == 'unread':
            notifications = notifications.filter(is_read=False)
        elif read_status == 'read':
            notifications = notifications.filter(is_read=True)
        
        search_query = self.request.GET.get('search')
        if search_query:
            notifications = notifications.filter(
                Q(title__icontains=search_query) |
                Q(message__icontains=search_query) |
                Q(recipient__username__icontains=search_query) |
                Q(recipient__first_name__icontains=search_query) |
                Q(recipient__last_name__icontains=search_query)
            )
        
        context['notifications'] = notifications[:100]  # Limit for performance
        context['notification_types'] = Notification.NOTIFICATION_TYPES
        context['current_type'] = notification_type or ''
        context['current_read'] = read_status or ''
        context['search_query'] = search_query or ''
        
        # Statistics
        context['total_notifications'] = Notification.objects.count()
        context['unread_notifications'] = Notification.objects.filter(is_read=False).count()
        context['today_notifications'] = Notification.objects.filter(
            created_at__date=timezone.now().date()
        ).count()
        
        return context

class AdminInvoiceView(AdminRequiredMixin, DetailView):
    model = Payment
    template_name = 'admin/payments/invoice.html'
    context_object_name = 'payment'
    pk_url_kwarg = 'payment_id'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment = self.object
        
        # Calculate payment percentage and remaining amount
        if payment.booking.total_price > 0:
            payment_percentage = round((payment.amount / payment.booking.total_price) * 100, 0)
        else:
            payment_percentage = 0
            
        remaining_amount = payment.booking.total_price - payment.amount
        
        context['payment_percentage'] = int(payment_percentage)
        context['remaining_amount'] = remaining_amount
        context['invoice'] = getattr(self.object, 'invoice', None)
        return context

class AdminAdditionalServicesView(AdminRequiredMixin, TemplateView):
    template_name = 'admin/services/additional_list.html'

    def get_context_data(self, **kwargs):
        from apps.bookings.models import AdditionalService
        context = super().get_context_data(**kwargs)
        additional_services = AdditionalService.objects.all().order_by('-created_at')
        context['additional_services'] = additional_services
        context['total_additional_services'] = additional_services.count()
        context['active_additional_services'] = additional_services.filter(is_active=True).count()
        return context

class AdminAdditionalServiceCreateView(AdminRequiredMixin, TemplateView):
    template_name = 'admin/services/additional_create.html'

    def get(self, request, *args, **kwargs):
        form = AdditionalServiceForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request, *args, **kwargs):
        form = AdditionalServiceForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Additional service created successfully!')
            return redirect('admin_panel:additional_services')
        return render(request, self.template_name, {'form': form})

class AdminAdditionalServiceEditView(AdminRequiredMixin, TemplateView):
    template_name = 'admin/services/additional_edit.html'

    def get(self, request, pk, *args, **kwargs):
        service = get_object_or_404(AdditionalService, pk=pk)
        form = AdditionalServiceForm(instance=service)
        return render(request, self.template_name, {'form': form, 'service': service})

    def post(self, request, pk, *args, **kwargs):
        service = get_object_or_404(AdditionalService, pk=pk)
        form = AdditionalServiceForm(request.POST, instance=service)
        if form.is_valid():
            form.save()
            messages.success(request, 'Additional service updated successfully!')
            return redirect('admin_panel:additional_services')
        return render(request, self.template_name, {'form': form, 'service': service})

@csrf_exempt
@require_POST
def toggle_additional_service_status(request, pk):
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    try:
        service = AdditionalService.objects.get(pk=pk)
        service.is_active = not service.is_active
        service.save()
        return JsonResponse({'success': True, 'is_active': service.is_active})
    except AdditionalService.DoesNotExist:
        return JsonResponse({'error': 'Additional service not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_GET
def get_available_workers(request):
    try:
        workers = User.objects.filter(role__name='worker', is_active=True)
        data = [
            {
                'id': worker.id,
                'name': worker.get_full_name(),
                'rating': round(worker.reviews_received.aggregate(avg=Avg('rating'))['avg'] or 0, 1)
            }
            for worker in workers
        ]
        return JsonResponse({'workers': data})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_POST
def assign_worker_to_booking(request):
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    try:
        data = json.loads(request.body.decode('utf-8'))
        booking_id = data.get('booking_id')
        worker_id = data.get('worker_id')
        if not booking_id or not worker_id:
            return JsonResponse({'error': 'Missing booking_id or worker_id'}, status=400)
        booking = Booking.objects.get(id=booking_id)
        worker = User.objects.get(id=worker_id, role__name='worker', is_active=True)
        booking.worker = worker
        # If booking is pending, promote to confirmed upon assignment
        if booking.status in ['pending', 'pending_payment']:
            booking.status = 'confirmed'
        booking.save()
        return JsonResponse({'success': True, 'status': booking.status})
    except Booking.DoesNotExist:
        return JsonResponse({'error': 'Booking not found'}, status=404)
    except User.DoesNotExist:
        return JsonResponse({'error': 'Worker not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_POST
def update_booking_status(request):
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    try:
        data = json.loads(request.body.decode('utf-8'))
        booking_id = data.get('booking_id')
        new_status = data.get('new_status')
        notes = data.get('notes', '')
        if not booking_id or not new_status:
            return JsonResponse({'error': 'Missing booking_id or new_status'}, status=400)
        booking = Booking.objects.get(id=booking_id)
        booking.status = new_status
        # Optionally, you could log notes somewhere if needed
        booking.save()
        return JsonResponse({'success': True})
    except Booking.DoesNotExist:
        return JsonResponse({'error': 'Booking not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_GET
def get_user_details(request, user_id):
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    try:
        user = User.objects.select_related('role').get(id=user_id)
        data = {
            'id': user.id,
            'username': user.username,
            'full_name': user.get_full_name(),
            'email': user.email,
            'phone': user.phone,
            'role': user.role.name if user.role else '',
            'is_active': user.is_active,
            'date_joined': user.date_joined.strftime('%Y-%m-%d %H:%M:%S'),
            'last_login': user.last_login.strftime('%Y-%m-%d %H:%M:%S') if user.last_login else None,
            'profile_image': user.profile_image.url if hasattr(user, 'profile_image') and user.profile_image else None,
        }
        return JsonResponse({'user': data})
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_POST
def edit_user_info(request, user_id):
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    try:
        user = User.objects.select_related('role').get(id=user_id)
        data = json.loads(request.body.decode('utf-8'))
        user.first_name = data.get('first_name', user.first_name)
        user.last_name = data.get('last_name', user.last_name)
        user.email = data.get('email', user.email)
        user.phone = data.get('phone', user.phone)
        # Update role if provided
        role_name = data.get('role')
        if role_name:
            from apps.accounts.models import Role
            role = Role.objects.filter(name=role_name).first()
            if role:
                user.role = role
        # Update is_active if provided
        if 'is_active' in data:
            user.is_active = bool(data['is_active'])
        user.save()
        return JsonResponse({'success': True, 'user': {
            'id': user.id,
            'username': user.username,
            'full_name': user.get_full_name(),
            'email': user.email,
            'phone': user.phone,
            'role': user.role.name if user.role else '',
            'is_active': user.is_active,
            'date_joined': user.date_joined.strftime('%Y-%m-%d %H:%M:%S'),
            'last_login': user.last_login.strftime('%Y-%m-%d %H:%M:%S') if user.last_login else None,
            'profile_image': user.profile_image.url if hasattr(user, 'profile_image') and user.profile_image else None,
        }})
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_POST
def toggle_user_status(request, user_id):
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    try:
        user = User.objects.get(id=user_id)
        user.is_active = not user.is_active
        user.save()
        return JsonResponse({'success': True, 'is_active': user.is_active})
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_POST
def create_user(request):
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    try:
        data = json.loads(request.body.decode('utf-8'))
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        first_name = data.get('first_name', '')
        last_name = data.get('last_name', '')
        phone = data.get('phone', '')
        role_name = data.get('role')
        is_active = bool(data.get('is_active', True))
        if not username or not email or not password or not role_name:
            return JsonResponse({'error': 'Missing required fields'}, status=400)
        from apps.accounts.models import Role
        role = Role.objects.filter(name=role_name).first()
        if not role:
            return JsonResponse({'error': 'Invalid role'}, status=400)
        if User.objects.filter(username=username).exists():
            return JsonResponse({'error': 'Username already exists'}, status=400)
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role=role,
            is_active=is_active
        )
        return JsonResponse({'success': True, 'user': {
            'id': user.id,
            'username': user.username,
            'full_name': user.get_full_name(),
            'email': user.email,
            'phone': user.phone,
            'role': user.role.name if user.role else '',
            'is_active': user.is_active,
            'date_joined': user.date_joined.strftime('%Y-%m-%d %H:%M:%S'),
            'last_login': user.last_login.strftime('%Y-%m-%d %H:%M:%S') if user.last_login else None,
            'profile_image': user.profile_image.url if hasattr(user, 'profile_image') and user.profile_image else None,
        }})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_GET
def get_service_details(request, service_id):
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    try:
        service = Service.objects.get(id=service_id)
        data = {
            'id': service.id,
            'name': service.name,
            'description': service.description,
            'base_price': float(service.base_price),
            'price_per_room': float(service.price_per_room),
            'price_per_sqft': float(service.price_per_sqft),
            'is_active': service.is_active,
        }
        return JsonResponse({'service': data})
    except Service.DoesNotExist:
        return JsonResponse({'error': 'Service not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_POST
def edit_service_info(request, service_id):
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    try:
        service = Service.objects.get(id=service_id)
        data = json.loads(request.body.decode('utf-8'))
        service.name = data.get('name', service.name)
        service.description = data.get('description', service.description)
        if 'base_price' in data:
            service.base_price = data['base_price']
        if 'price_per_room' in data:
            service.price_per_room = data['price_per_room']
        if 'price_per_sqft' in data:
            service.price_per_sqft = data['price_per_sqft']
        if 'is_active' in data:
            service.is_active = bool(data['is_active'])
        service.save()
        return JsonResponse({'success': True, 'service': {
            'id': service.id,
            'name': service.name,
            'description': service.description,
            'base_price': float(service.base_price),
            'price_per_room': float(service.price_per_room),
            'price_per_sqft': float(service.price_per_sqft),
            'is_active': service.is_active,
        }})
    except Service.DoesNotExist:
        return JsonResponse({'error': 'Service not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_POST
def toggle_service_status(request, service_id):
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    try:
        service = Service.objects.get(id=service_id)
        service.is_active = not service.is_active
        service.save()
        return JsonResponse({'success': True, 'is_active': service.is_active})
    except Service.DoesNotExist:
        return JsonResponse({'error': 'Service not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_POST
def create_service(request):
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    try:
        data = json.loads(request.body.decode('utf-8'))
        name = data.get('name')
        description = data.get('description', '')
        base_price = data.get('base_price')
        price_per_room = data.get('price_per_room')
        price_per_sqft = data.get('price_per_sqft')
        is_active = bool(data.get('is_active', True))
        if not name or base_price is None or price_per_room is None or price_per_sqft is None:
            return JsonResponse({'error': 'Missing required fields'}, status=400)
        service = Service.objects.create(
            name=name,
            description=description,
            base_price=base_price,
            price_per_room=price_per_room,
            price_per_sqft=price_per_sqft,
            is_active=is_active
        )
        return JsonResponse({'success': True, 'service': {
            'id': service.id,
            'name': service.name,
            'description': service.description,
            'base_price': float(service.base_price),
            'price_per_room': float(service.price_per_room),
            'price_per_sqft': float(service.price_per_sqft),
            'is_active': service.is_active,
        }})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_GET
def get_service_stats(request, service_id):
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    try:
        from django.utils import timezone
        from datetime import timedelta
        service = Service.objects.get(id=service_id)
        total_bookings = service.booking_set.count()
        total_revenue = service.booking_set.aggregate(total=Sum('payment__amount'))['total'] or 0
        avg_rating = service.booking_set.aggregate(avg=Avg('review__rating'))['avg'] or 0
        # Bookings this month
        now = timezone.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        bookings_this_month = service.booking_set.filter(created_at__gte=month_start).count()
        data = {
            'total_bookings': total_bookings,
            'total_revenue': float(total_revenue),
            'avg_rating': round(avg_rating, 1) if avg_rating else 0,
            'bookings_this_month': bookings_this_month,
        }
        return JsonResponse({'stats': data})
    except Service.DoesNotExist:
        return JsonResponse({'error': 'Service not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

class AdminServiceCreateView(AdminRequiredMixin, TemplateView):
    template_name = 'admin/services/create.html'

    def get(self, request, *args, **kwargs):
        from apps.bookings.models import Service
        from django import forms
        class ServiceForm(forms.ModelForm):
            class Meta:
                model = Service
                fields = ['name', 'description', 'base_price', 'price_per_room', 'price_per_sqft', 'is_active']
                widgets = {
                    'name': forms.TextInput(attrs={'class': 'form-control'}),
                    'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
                    'base_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
                    'price_per_room': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
                    'price_per_sqft': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
                    'is_active': forms.Select(choices=[(True, 'Active'), (False, 'Inactive')], attrs={'class': 'form-control'}),
                }
        form = ServiceForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request, *args, **kwargs):
        from apps.bookings.models import Service
        from django import forms
        class ServiceForm(forms.ModelForm):
            class Meta:
                model = Service
                fields = ['name', 'description', 'base_price', 'price_per_room', 'price_per_sqft', 'is_active']
                widgets = {
                    'name': forms.TextInput(attrs={'class': 'form-control'}),
                    'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
                    'base_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
                    'price_per_room': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
                    'price_per_sqft': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
                    'is_active': forms.Select(choices=[(True, 'Active'), (False, 'Inactive')], attrs={'class': 'form-control'}),
                }
        form = ServiceForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Service created successfully!')
            return redirect('admin_panel:services')
        return render(request, self.template_name, {'form': form})

@require_GET
def get_payment_details(request, payment_id):
    """Get detailed payment information for modal display"""
    try:
        payment = Payment.objects.select_related(
            'customer', 'booking', 'booking__service', 'booking__service_address'
        ).get(id=payment_id)
        
        data = {
            'id': payment.id,
            'transaction_id': payment.transaction_id,
            'amount': float(payment.amount),
            'payment_method': payment.get_payment_method_display(),
            'status': payment.get_status_display(),
            'status_class': 'success' if payment.status == 'completed' else 'warning' if payment.status == 'pending' else 'danger',
            'payment_date': payment.payment_date.strftime('%B %d, %Y at %I:%M %p'),
            'customer': {
                'name': payment.customer.get_full_name(),
                'email': payment.customer.email,
                'phone': payment.customer.phone,
                'profile_image': payment.customer.profile_image.url if payment.customer.profile_image else None
            },
            'booking': {
                'id': payment.booking.id,
                'service_name': payment.booking.service.name,
                'scheduled_date': payment.booking.scheduled_date.strftime('%B %d, %Y'),
                'total_price': float(payment.booking.total_price),
                'remaining_amount': float(payment.booking.remaining_amount) if hasattr(payment.booking, 'remaining_amount') else 0,
                'address': payment.booking.service_address.full_address if payment.booking.service_address else 'N/A'
            },
            'is_advance_payment': payment.amount < payment.booking.total_price,
            'payment_percentage': round((payment.amount / payment.booking.total_price) * 100, 1) if payment.booking.total_price > 0 else 0
        }
        
        return JsonResponse({'success': True, 'payment': data})
        
    except Payment.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Payment not found'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@require_GET
def get_notification_details(request, notification_id):
    """Get detailed notification information for modal display"""
    try:
        notification = Notification.objects.select_related(
            'recipient', 'booking', 'payment', 'booking__service'
        ).get(id=notification_id)
        
        data = {
            'id': notification.id,
            'title': notification.title,
            'message': notification.message,
            'notification_type': notification.get_notification_type_display(),
            'priority': notification.get_priority_display(),
            'priority_class': {
                'urgent': 'danger',
                'high': 'warning', 
                'medium': 'info',
                'low': 'secondary'
            }.get(notification.priority, 'info'),
            'is_read': notification.is_read,
            'created_at': notification.created_at.strftime('%B %d, %Y at %I:%M %p'),
            'read_at': notification.read_at.strftime('%B %d, %Y at %I:%M %p') if notification.read_at else None,
            'recipient': {
                'name': notification.recipient.get_full_name(),
                'email': notification.recipient.email,
                'role': notification.recipient.role.name if notification.recipient.role else 'No Role',
                'profile_image': notification.recipient.profile_image.url if notification.recipient.profile_image else None
            },
            'booking': None,
            'payment': None
        }
        
        if notification.booking:
            data['booking'] = {
                'id': notification.booking.id,
                'service_name': notification.booking.service.name,
                'status': notification.booking.get_status_display(),
                'scheduled_date': notification.booking.scheduled_date.strftime('%B %d, %Y'),
                'total_price': float(notification.booking.total_price)
            }
        
        if notification.payment:
            data['payment'] = {
                'id': notification.payment.id,
                'transaction_id': notification.payment.transaction_id,
                'amount': float(notification.payment.amount),
                'status': notification.payment.get_status_display()
            }
        
        return JsonResponse({'success': True, 'notification': data})
        
    except Notification.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Notification not found'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@csrf_exempt
@require_POST
def mark_notification_read(request, notification_id):
    """Mark a notification as read"""
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        notification = Notification.objects.get(id=notification_id)
        notification.mark_as_read()
        return JsonResponse({'success': True, 'is_read': True})
    except Notification.DoesNotExist:
        return JsonResponse({'error': 'Notification not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_POST
def delete_notification(request, notification_id):
    """Delete a notification"""
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        notification = Notification.objects.get(id=notification_id)
        notification.delete()
        return JsonResponse({'success': True})
    except Notification.DoesNotExist:
        return JsonResponse({'error': 'Notification not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_POST
def mark_multiple_notifications_read(request):
    """Mark multiple notifications as read"""
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        data = json.loads(request.body.decode('utf-8'))
        notification_ids = data.get('notification_ids', [])
        
        if not notification_ids:
            return JsonResponse({'error': 'No notification IDs provided'}, status=400)
        
        updated_count = Notification.objects.filter(
            id__in=notification_ids
        ).update(is_read=True, read_at=timezone.now())
        
        return JsonResponse({'success': True, 'updated_count': updated_count})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_POST
def clear_old_notifications(request):
    """Clear old read notifications (30+ days)"""
    if not (request.user.is_authenticated and hasattr(request.user, 'role') and request.user.role and request.user.role.name == 'admin'):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        thirty_days_ago = timezone.now() - timedelta(days=30)
        deleted_count = Notification.objects.filter(
            is_read=True,
            created_at__lt=thirty_days_ago
        ).delete()[0]
        
        return JsonResponse({'success': True, 'deleted_count': deleted_count})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@require_GET
def get_reports_data(request):
    """Get reports data for different time periods"""
    try:
        period = request.GET.get('period', '30')  # Default to 30 days
        days = int(period)
        
        now = timezone.now()
        start_date = now.date() - timedelta(days=days)
        
        # Daily bookings data
        daily_bookings = []
        for i in range(days):
            date = start_date + timedelta(days=i)
            count = Booking.objects.filter(
                created_at__date=date
            ).exclude(status='pending_creation').count()
            daily_bookings.append({
                'date': date.strftime('%Y-%m-%d'),
                'bookings': count
            })
        
        # Service popularity
        service_popularity = Service.objects.annotate(
            booking_count=Count('booking', filter=Q(
                booking__created_at__date__gte=start_date
            ))
        ).filter(booking_count__gt=0).order_by('-booking_count')[:5]
        
        service_data = []
        for service in service_popularity:
            service_data.append({
                'name': service.name,
                'bookings': service.booking_count
            })
        
        # Top customers
        top_customers = User.objects.filter(
            role__name='customer'
        ).annotate(
            booking_count=Count('bookings', filter=Q(
                bookings__created_at__date__gte=start_date
            )),
            total_spent=Sum('bookings__payment__amount', filter=Q(
                bookings__payment__status='completed',
                bookings__created_at__date__gte=start_date
            ))
        ).filter(booking_count__gt=0).order_by('-total_spent')[:10]
        
        customer_data = []
        for customer in top_customers:
            customer_data.append({
                'name': customer.get_full_name(),
                'bookings': customer.booking_count,
                'total_spent': float(customer.total_spent or 0)
            })
        
        # Worker performance
        worker_performance = User.objects.filter(
            role__name='worker'
        ).annotate(
            completed_jobs=Count('assigned_bookings', filter=Q(
                assigned_bookings__status='completed',
                assigned_bookings__created_at__date__gte=start_date
            )),
            total_earnings=Sum('assigned_bookings__payment__amount', filter=Q(
                assigned_bookings__payment__status='completed',
                assigned_bookings__created_at__date__gte=start_date
            )),
            avg_rating=Avg('reviews_received__rating')
        ).filter(completed_jobs__gt=0).order_by('-completed_jobs')[:10]
        
        worker_data = []
        for worker in worker_performance:
            worker_data.append({
                'name': worker.get_full_name(),
                'completed_jobs': worker.completed_jobs,
                'total_earnings': float(worker.total_earnings or 0),
                'avg_rating': float(worker.avg_rating or 0)
            })
        
        # Revenue breakdown
        revenue_breakdown = Payment.objects.filter(
            status='completed',
            payment_date__date__gte=start_date
        ).values('payment_method').annotate(
            total=Sum('amount'),
            count=Count('id')
        ).order_by('-total')
        
        # Calculate total revenue for percentage calculation
        total_revenue = sum(payment['total'] for payment in revenue_breakdown)
        
        payment_data = []
        for payment in revenue_breakdown:
            percentage = (payment['total'] / total_revenue * 100) if total_revenue > 0 else 0
            payment_data.append({
                'method': payment['payment_method'],
                'total': float(payment['total']),
                'count': payment['count'],
                'percentage': round(percentage, 1)
            })
        
        return JsonResponse({
            'success': True,
            'data': {
                'daily_bookings': daily_bookings,
                'service_popularity': service_data,
                'top_customers': customer_data,
                'worker_performance': worker_data,
                'revenue_breakdown': payment_data
            }
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@require_GET
def get_review_details(request, review_id):
    from apps.reviews.models import Review
    try:
        review = Review.objects.select_related('customer', 'worker', 'booking', 'booking__service').get(id=review_id)
        data = {
            'review': {
                'id': review.id,
                'rating': review.rating,
                'comment': review.comment,
                'created_at': review.created_at.strftime('%B %d, %Y at %I:%M %p'),
                'customer_name': review.customer.get_full_name() if review.customer else '',
                'customer_email': review.customer.email if review.customer else '',
                'customer_profile_image': review.customer.profile_image.url if getattr(review.customer, 'profile_image', None) else '',
                'worker_name': review.worker.get_full_name() if review.worker else '',
                'worker_role': getattr(review.worker, 'role', None).name if getattr(review.worker, 'role', None) else '',
                'worker_profile_image': review.worker.profile_image.url if getattr(review.worker, 'profile_image', None) else '',
                'booking_id': review.booking.id if review.booking else '',
                'booking_service': review.booking.service.name if review.booking and review.booking.service else '',
            }
        }
        return JsonResponse(data)
    except Review.DoesNotExist:
        return JsonResponse({'error': 'Review not found.'}, status=404)