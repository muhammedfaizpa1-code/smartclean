from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.db.models import Q
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from .models import Notification

class NotificationListView(LoginRequiredMixin, ListView):
    model = Notification
    context_object_name = 'notifications'
    paginate_by = 20
    
    def get_template_names(self):
        # Use worker-specific template for workers
        if self.request.user.user_type == 'worker':
            return ['notifications/worker_list.html']
        else:
            return ['notifications/list.html']
    
    def get_queryset(self):
        return Notification.objects.filter(
            recipient=self.request.user
        ).select_related('booking', 'payment').order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['unread_count'] = self.get_queryset().filter(is_read=False).count()
        return context

class AdminNotificationView(LoginRequiredMixin, ListView):
    model = Notification
    template_name = 'notifications/admin_list.html'
    context_object_name = 'notifications'
    paginate_by = 50
    
    def dispatch(self, request, *args, **kwargs):
        # Only allow admin users
        if not (request.user.is_authenticated and request.user.user_type == 'admin'):
            messages.error(request, 'Access denied. Admin privileges required.')
            return redirect('accounts:dashboard')
        return super().dispatch(request, *args, **kwargs)
    
    def get_queryset(self):
        queryset = Notification.objects.select_related(
            'recipient', 'booking', 'payment'
        ).order_by('-created_at')
        
        # Filter by notification type
        notification_type = self.request.GET.get('type')
        if notification_type:
            queryset = queryset.filter(notification_type=notification_type)
        
        # Filter by read status
        read_status = self.request.GET.get('read')
        if read_status == 'unread':
            queryset = queryset.filter(is_read=False)
        elif read_status == 'read':
            queryset = queryset.filter(is_read=True)
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(message__icontains=search) |
                Q(recipient__username__icontains=search) |
                Q(recipient__first_name__icontains=search) |
                Q(recipient__last_name__icontains=search)
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['notification_types'] = Notification.NOTIFICATION_TYPES
        context['current_type'] = self.request.GET.get('type', '')
        context['current_read'] = self.request.GET.get('read', '')
        context['search_query'] = self.request.GET.get('search', '')
        
        # Statistics
        context['total_notifications'] = Notification.objects.count()
        context['unread_notifications'] = Notification.objects.filter(is_read=False).count()
        context['today_notifications'] = Notification.objects.filter(
            created_at__date=timezone.now().date()
        ).count()
        
        return context

@login_required
def unread_count(request):
    """AJAX endpoint to get unread notification count"""
    try:
        count = Notification.objects.filter(
            recipient=request.user,
            is_read=False
        ).count()
        return JsonResponse({'count': count})
    except Exception as e:
        return JsonResponse({'count': 0, 'error': str(e)})

@login_required
@require_POST
def mark_as_read(request, pk):
    """Mark a specific notification as read"""
    try:
        notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
        notification.mark_as_read()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
            return JsonResponse({'success': True})
        
        # Redirect to the notification's URL
        return redirect(notification.get_url())
    except Exception as e:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
            return JsonResponse({'success': False, 'error': str(e)})
        messages.error(request, 'Failed to mark notification as read.')
        return redirect('notifications:list')

@login_required
@require_POST
def mark_all_as_read(request):
    """Mark all notifications as read for the current user"""
    try:
        updated = Notification.objects.filter(
            recipient=request.user,
            is_read=False
        ).update(is_read=True, read_at=timezone.now())
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
            return JsonResponse({'success': True, 'updated': updated})
        
        messages.success(request, f'{updated} notifications marked as read.')
        return redirect('notifications:list')
    except Exception as e:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
            return JsonResponse({'success': False, 'error': str(e)})
        messages.error(request, 'Failed to mark notifications as read.')
        return redirect('notifications:list')

@login_required
@require_POST
def delete_notification(request, pk):
    """Delete a specific notification"""
    try:
        notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
        notification.delete()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
            return JsonResponse({'success': True})
        
        messages.success(request, 'Notification deleted.')
        return redirect('notifications:list')
    except Exception as e:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
            return JsonResponse({'success': False, 'error': str(e)})
        messages.error(request, 'Failed to delete notification.')
        return redirect('notifications:list')