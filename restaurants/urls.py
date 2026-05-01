from django.urls import path
from . import views

urlpatterns = [
    path('', views.RestaurantListView.as_view(), name='restaurant_list'),
    path('<int:pk>/', views.RestaurantDetailView.as_view(), name='restaurant_detail'),
    path('staff/', views.StaffManageRestaurantView.as_view(), name='staff_manage_restaurant'),
    path('staff/tables/', views.staff_manage_tables, name='staff_manage_tables'),
    path('booking/<int:booking_id>/review/', views.leave_review, name='leave_review'),
]
