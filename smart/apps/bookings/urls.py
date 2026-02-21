from django.urls import path
from . import views

app_name = 'bookings'

urlpatterns = [
    path('', views.BookingListView.as_view(), name='list'),
    path('create/', views.BookingCreateView.as_view(), name='create'),
    path('<int:pk>/', views.BookingDetailView.as_view(), name='detail'),
    path('<int:pk>/update/', views.BookingUpdateView.as_view(), name='update'),
    path('<int:pk>/reschedule/', views.reschedule_booking, name='reschedule'),
    path('<int:pk>/cancel/', views.cancel_booking, name='cancel'),
    path('<int:pk>/worker-update-status/', views.worker_update_status, name='worker_update_status'),
    path('<int:pk>/collect-payment/', views.collect_remaining_payment, name='collect_payment'),
    path('calculate-price/', views.calculate_price, name='calculate_price'),
]