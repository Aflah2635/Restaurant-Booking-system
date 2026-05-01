from django.urls import path
from . import views

urlpatterns = [
    path('mine/', views.CustomerBookingListView.as_view(), name='customer_booking_list'),
    path('new/', views.create_booking, name='create_booking'),
    path('staff/bookings/', views.StaffBookingListView.as_view(), name='staff_booking_list'),
    path('staff/dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path('<int:booking_id>/change-status/<str:new_status>/', views.change_booking_status, name='change_booking_status'),
    path('api/available-slots/', views.get_available_slots, name='api_available_slots'),
    
    # Orders and Bills
    path('staff/orders/', views.staff_orders_list, name='staff_orders_list'),
    path('staff/bookings/<int:booking_id>/order/', views.create_order, name='create_order'),
    path('staff/orders/<int:order_id>/make-bill/', views.make_bill, name='make_bill'),
    path('staff/orders/<int:order_id>/mark-paid/', views.mark_paid, name='mark_paid'),
    path('mine/bill/<int:order_id>/', views.customer_view_bill, name='customer_view_bill'),
]
