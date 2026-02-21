from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import CreateView, ListView
from django.urls import reverse_lazy
from django.contrib import messages
from .models import Review
from .forms import ReviewForm
from apps.bookings.models import Booking

class CreateReviewView(LoginRequiredMixin, CreateView):
    model = Review
    form_class = ReviewForm
    template_name = 'reviews/create.html'
    success_url = reverse_lazy('bookings:list')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        booking_id = self.kwargs['booking_id']
        context['booking'] = get_object_or_404(
            Booking, 
            id=booking_id, 
            customer=self.request.user,
            status='completed'
        )
        return context
    
    def form_valid(self, form):
        booking_id = self.kwargs['booking_id']
        booking = get_object_or_404(
            Booking, 
            id=booking_id, 
            customer=self.request.user,
            status='completed'
        )
        
        form.instance.booking = booking
        form.instance.customer = self.request.user
        form.instance.worker = booking.worker
        
        messages.success(self.request, 'Review submitted successfully!')
        return super().form_valid(form)

class ReviewListView(LoginRequiredMixin, ListView):
    model = Review
    context_object_name = 'reviews'
    paginate_by = 10
    
    def get_template_names(self):
        # Use worker-specific template for workers
        if self.request.user.user_type == 'worker':
            return ['reviews/worker_list.html']
        else:
            return ['reviews/list.html']
    
    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'customer':
            return Review.objects.filter(customer=user).select_related('booking', 'worker').order_by('-created_at')
        elif user.user_type == 'worker':
            return Review.objects.filter(worker=user).select_related('booking', 'customer').order_by('-created_at')
        elif user.user_type == 'admin':
            return Review.objects.all().select_related('booking', 'customer', 'worker').order_by('-created_at')
        return Review.objects.none()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        if self.request.user.user_type == 'worker':
            reviews = self.get_queryset()
            if reviews:
                # Calculate average rating
                total_rating = sum(review.rating for review in reviews)
                context['average_rating'] = round(total_rating / len(reviews), 1)
                context['total_reviews'] = len(reviews)
                
                # Rating distribution
                context['rating_distribution'] = {
                    5: reviews.filter(rating=5).count(),
                    4: reviews.filter(rating=4).count(),
                    3: reviews.filter(rating=3).count(),
                    2: reviews.filter(rating=2).count(),
                    1: reviews.filter(rating=1).count(),
                }
            else:
                context['average_rating'] = 0
                context['total_reviews'] = 0
                context['rating_distribution'] = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}
        
        return context