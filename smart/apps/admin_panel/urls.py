from django.urls import path
from . import views
from .views import get_available_workers, assign_worker_to_booking, update_booking_status, AdminInvoiceView

app_name = 'admin_panel'

urlpatterns = [
    path('dashboard/', views.AdminDashboardView.as_view(), name='dashboard'),
    path('bookings/', views.AdminBookingListView.as_view(), name='bookings'),
    path('bookings/<int:pk>/', views.AdminBookingDetailView.as_view(), name='booking_detail'),
    path('bookings/<int:pk>/update/', views.AdminBookingUpdateView.as_view(), name='booking_update'),
    path('users/', views.AdminUserListView.as_view(), name='users'),
    path('services/', views.AdminServicesView.as_view(), name='services'),
    path('services/add/', views.AdminServiceCreateView.as_view(), name='add_service'),
    path('services/additional/', views.AdminAdditionalServicesView.as_view(), name='additional_services'),
    path('services/additional/add/', views.AdminAdditionalServiceCreateView.as_view(), name='add_additional_service'),
    path('services/additional/<int:pk>/edit/', views.AdminAdditionalServiceEditView.as_view(), name='edit_additional_service'),
        path('services/additional/<int:pk>/toggle-status/', views.toggle_additional_service_status, name='toggle_additional_service_status'),
    path('payments/', views.AdminPaymentsView.as_view(), name='payments'),
    path('reviews/', views.AdminReviewsView.as_view(), name='reviews'),

    path('reports/', views.AdminReportsView.as_view(), name='reports'),
    path('reports/data/', views.get_reports_data, name='reports_data'),
    path('payments/<int:payment_id>/details/', views.get_payment_details, name='payment_details'),
    path('notifications/<int:notification_id>/details/', views.get_notification_details, name='notification_details'),
    
    path('notifications/', views.AdminNotificationView.as_view(), name='notifications'),
]

urlpatterns += [
    path('api/workers/', get_available_workers, name='api_workers'),
    path('api/assign-worker/', assign_worker_to_booking, name='api_assign_worker'),
    path('api/update-booking-status/', update_booking_status, name='api_update_booking_status'),
    path('api/users/<int:user_id>/', views.get_user_details, name='api_user_details'),
    path('api/users/<int:user_id>/edit/', views.edit_user_info, name='api_user_edit'),
    path('api/users/<int:user_id>/toggle-status/', views.toggle_user_status, name='api_user_toggle_status'),
    path('api/users/create/', views.create_user, name='api_user_create'),
    path('api/services/<int:service_id>/', views.get_service_details, name='api_service_details'),
    path('api/services/<int:service_id>/edit/', views.edit_service_info, name='api_service_edit'),
    path('api/services/<int:service_id>/toggle-status/', views.toggle_service_status, name='api_service_toggle_status'),
    path('api/services/create/', views.create_service, name='api_service_create'),
    path('api/services/<int:service_id>/stats/', views.get_service_stats, name='api_service_stats'),
    path('api/notifications/<int:notification_id>/mark-read/', views.mark_notification_read, name='api_notification_mark_read'),
    path('api/notifications/<int:notification_id>/delete/', views.delete_notification, name='api_notification_delete'),
    path('api/notifications/mark-multiple-read/', views.mark_multiple_notifications_read, name='api_notifications_mark_multiple_read'),
    path('api/notifications/clear-old/', views.clear_old_notifications, name='api_notifications_clear_old'),
    path('invoice/<int:payment_id>/', AdminInvoiceView.as_view(), name='admin_invoice'),
    path('api/reviews/<int:review_id>/details/', views.get_review_details, name='api_review_details'),
]