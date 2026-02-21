from django.shortcuts import render
from django.views.generic import TemplateView
from apps.bookings.models import Service
from apps.reviews.models import Review

class HomeView(TemplateView):
    template_name = 'core/home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['services'] = Service.objects.filter(is_active=True)[:3]
        context['recent_reviews'] = Review.objects.filter(rating__gte=4).order_by('-created_at')[:3]
        return context

class AboutView(TemplateView):
    template_name = 'core/about.html'

class ServicesView(TemplateView):
    template_name = 'core/services.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['services'] = Service.objects.filter(is_active=True)
        return context

class ContactView(TemplateView):
    template_name = 'core/contact.html'