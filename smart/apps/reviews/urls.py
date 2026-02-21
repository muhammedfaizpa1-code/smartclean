from django.urls import path
from . import views

app_name = 'reviews'

urlpatterns = [
    path('create/<int:booking_id>/', views.CreateReviewView.as_view(), name='create'),
    path('list/', views.ReviewListView.as_view(), name='list'),
]